#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数据备份与恢复工具（v2.0 新增）。

解决问题：
- 名单/档案/导出/进度等数据丢失
- 误删一个经理档案
- 设备迁移

使用：
    from data_backup import backup_all, restore_all
    backup_path = backup_all()  # → <运行数据目录>/backups/skill_backup_20260728_1200.zip
    restore_all(backup_path)    # 从备份恢复

CLI:
    python data_backup.py backup
    python data_backup.py restore <运行数据目录>/backups/skill_backup_20260728_1200.zip
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import zipfile
import argparse
import tempfile
from pathlib import Path
from datetime import datetime
from typing import Dict

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))


# ============================================================
# 备份
# ============================================================

def backup_all(output_dir: str = None) -> str:
    """备份所有数据目录到 zip 文件。

    Args:
        output_dir: 输出目录（默认 data/backups/）

    Returns:
        str: 备份文件路径
    """
    import _common

    _common.ensure_dirs()

    if output_dir is None:
        output_dir = os.path.join(_common.DATA_DIR, "backups")
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(output_dir, f"skill_backup_{timestamp}.zip")

    # 待备份目录：roster, managers, exports, change_log, progress 与全部历史轨迹
    backup_dirs = [
        "managers", "exports", "change_log", "progress",
        "qa_history", "viewpoints_history", "style_history", "track_records",
    ]
    backup_files = [
        "roster.json", "manager_index.json", "famous_managers_2025_2026.json",
        "runtime_status.json",
    ]

    with zipfile.ZipFile(backup_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        # 备份子目录
        for d in backup_dirs:
            full_dir = os.path.join(_common.DATA_DIR, d)
            if not os.path.isdir(full_dir):
                continue
            for f in os.listdir(full_dir):
                full = os.path.join(full_dir, f)
                if os.path.isfile(full):
                    zf.write(full, f"data/{d}/{f}")
                    print(f"  + {d}/{f}")

        # 备份顶层文件
        for f in backup_files:
            full = os.path.join(_common.DATA_DIR, f)
            if os.path.isfile(full):
                zf.write(full, f"data/{f}")
                print(f"  + {f}")

        # 添加 manifest
        manifest = {
            "backup_at": timestamp,
            "skill_name": "my-fund-manager",
            "skill_version": _common.get_skill_version(),
            "data_dirs_backed_up": backup_dirs,
            "data_files_backed_up": backup_files,
            "note": "通过 data_backup.py restore 恢复；默认跳过已有文件，--overwrite 才覆盖",
        }
        zf.writestr("MANIFEST.json", json.dumps(manifest, ensure_ascii=False, indent=2))

    size = os.path.getsize(backup_path)
    print(f"\n✅ 备份完成: {backup_path} ({size/1024:.1f} KB)")
    return backup_path


# ============================================================
# 恢复
# ============================================================

def _restore_target(data_root, member_name):
    normalized = member_name.replace("\\", "/")
    if not normalized.startswith("data/"):
        raise ValueError("not a data member")
    rel_path = normalized[len("data/"):]
    if not rel_path or "\x00" in rel_path or os.path.isabs(rel_path) or os.path.splitdrive(rel_path)[0]:
        raise ValueError("unsafe path")
    parts = rel_path.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise ValueError("unsafe path")
    if os.name == "nt":
        reserved = {"CON", "PRN", "AUX", "NUL"}
        reserved.update("COM%d" % i for i in range(1, 10))
        reserved.update("LPT%d" % i for i in range(1, 10))
        for part in parts:
            canonical = part.rstrip(" .")
            if part != canonical or not canonical or canonical.split(".", 1)[0].upper() in reserved:
                raise ValueError("unsafe windows path")
    target = os.path.abspath(os.path.join(data_root, rel_path))
    try:
        inside = os.path.commonpath([data_root, target]) == data_root
    except ValueError:
        inside = False
    if not inside:
        raise ValueError("path escapes data root")
    return rel_path, target


def _has_symlink_parent(data_root, target):
    relative = os.path.relpath(target, data_root)
    current = data_root
    for part in relative.split(os.sep)[:-1]:
        current = os.path.join(current, part)
        if os.path.islink(current):
            return True
    return False


def restore_all(backup_path: str, overwrite: bool = False) -> Dict:
    """从备份 zip 恢复所有数据。

    先校验并暂存全部成员，再提交替换；提交失败时回滚已替换文件。
    overwrite 为 False 时跳过已有文件。
    """
    import _common
    p = Path(backup_path)
    if not p.exists():
        return {"success": False, "reason": f"备份文件不存在: {backup_path}"}

    data_root = os.path.abspath(_common.DATA_DIR)
    restored_files = 0
    skipped_files = 0
    rejected_files = 0

    try:
        with zipfile.ZipFile(backup_path, "r") as zf:
            members = []
            seen = set()
            for info in zf.infolist():
                name = info.filename.replace("\\", "/")
                if info.is_dir() or name == "MANIFEST.json":
                    continue
                if not name.startswith("data/"):
                    continue
                try:
                    rel_path, target = _restore_target(data_root, name)
                    member_key = os.path.normcase(rel_path)
                    if member_key in seen:
                        raise ValueError("duplicate member")
                    if overwrite and os.path.isdir(target):
                        raise ValueError("target is a directory")
                    if _has_symlink_parent(data_root, target):
                        raise ValueError("symlink parent")
                except ValueError:
                    rejected_files += 1
                    continue
                seen.add(os.path.normcase(rel_path))
                members.append((info, rel_path, target))

            if rejected_files:
                return {
                    "success": False,
                    "reason": "备份包含不安全或重复路径，未恢复任何文件",
                    "restored_files": 0,
                    "skipped_files": 0,
                    "rejected_files": rejected_files,
                    "backup_path": backup_path,
                }

            bad_member = zf.testzip()
            if bad_member:
                return {
                    "success": False,
                    "reason": "备份文件校验失败，未恢复任何文件",
                    "restored_files": 0,
                    "skipped_files": 0,
                    "rejected_files": 0,
                    "backup_path": backup_path,
                }

            _common.ensure_dirs()
            parent_dir = os.path.dirname(data_root)
            os.makedirs(parent_dir, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix=".my-fund-manager-restore-", dir=parent_dir) as tmp:
                stage_root = os.path.join(tmp, "stage")
                backup_root = os.path.join(tmp, "backup")
                pending = []
                for info, rel_path, target in members:
                    if os.path.lexists(target) and not overwrite:
                        skipped_files += 1
                        continue
                    staged = os.path.join(stage_root, rel_path)
                    os.makedirs(os.path.dirname(staged), exist_ok=True)
                    with zf.open(info) as src, open(staged, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    pending.append((staged, target))

                replaced = []
                try:
                    for staged, target in pending:
                        os.makedirs(os.path.dirname(target), exist_ok=True)
                        backup = None
                        if os.path.lexists(target):
                            backup = os.path.join(backup_root, os.path.relpath(target, data_root))
                            os.makedirs(os.path.dirname(backup), exist_ok=True)
                            os.replace(target, backup)
                        replaced.append((target, backup))
                        os.replace(staged, target)
                except OSError as exc:
                    rollback_errors = []
                    for target, backup in reversed(replaced):
                        try:
                            if os.path.lexists(target):
                                os.remove(target)
                            if backup is not None and os.path.lexists(backup):
                                os.replace(backup, target)
                        except OSError as rollback_exc:
                            rollback_errors.append(str(rollback_exc))
                    reason = f"恢复提交失败: {exc}"
                    if rollback_errors:
                        recovery = os.path.join(data_root, f"restore_recovery_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
                        try:
                            if os.path.isdir(backup_root):
                                os.replace(backup_root, recovery)
                                reason += f"；回滚备份已保留在 {recovery}"
                        except OSError as recovery_exc:
                            reason += f"；回滚备份保留失败: {recovery_exc}"
                        reason += f"；回滚失败: {'; '.join(rollback_errors)}"
                    return {
                        "success": False,
                        "reason": reason,
                        "restored_files": 0,
                        "skipped_files": skipped_files,
                        "rejected_files": 0,
                        "backup_path": backup_path,
                    }

                restored_files = len(pending)
    except (zipfile.BadZipFile, OSError, RuntimeError) as exc:
        return {
            "success": False,
            "reason": "备份文件无法读取: %s" % exc,
            "restored_files": 0,
            "skipped_files": skipped_files,
            "rejected_files": rejected_files,
            "backup_path": backup_path,
        }

    return {
        "success": True,
        "restored_files": restored_files,
        "skipped_files": skipped_files,
        "rejected_files": rejected_files,
        "backup_path": backup_path,
    }


# ============================================================
# CLI
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="我的基金经理 - 数据备份与恢复")
    parser.add_argument("command", nargs="?", help="backup / restore / list；也兼容 --action")
    parser.add_argument("path", nargs="?", help="restore 时为备份文件路径")
    parser.add_argument("--action", dest="action_option", choices=["backup", "restore", "list"])
    parser.add_argument("--overwrite", action="store_true", help="restore 时覆盖已有文件")

    args = parser.parse_args()
    if args.command in {"backup", "restore", "list"}:
        action = args.command
        path = args.path
    else:
        action = args.action_option or "backup"
        path = args.path or args.command

    if action == "backup":
        path = backup_all()
        print(f"备份文件：{path}")
    elif action == "restore":
        if not path:
            print("用法: data_backup.py restore <备份文件路径>")
            return 1
        result = restore_all(path, overwrite=args.overwrite)
        if result["success"]:
            print(f"✅ 恢复完成：{result['restored_files']} 文件")
            if result["skipped_files"]:
                print(f"⚠️ 跳过：{result['skipped_files']} 文件已存在（可用 --overwrite 覆盖）")
        elif result.get("rejected_files"):
            print(f"❌ 拒绝恢复：{result['rejected_files']} 个路径不安全")
            return 1
        else:
            print(f"❌ 失败：{result.get('reason', '未知错误')}")
            return 1
    elif action == "list":
        import _common
        backup_dir = os.path.join(_common.DATA_DIR, "backups")
        if not os.path.isdir(backup_dir):
            print("📭 没有备份")
            return 0
        files = sorted(os.listdir(backup_dir), reverse=True)
        for f in files:
            if f.endswith(".zip"):
                full = os.path.join(backup_dir, f)
                print(f"  {f} ({os.path.getsize(full)/1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# LOGGING_AND_COMMENTS_DECISIONS: 备份文件清单与恢复结果走 stdout；拒绝路径时只报数量，不回显潜在恶意文件名。

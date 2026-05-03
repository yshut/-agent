"""
元器件记忆管理器。

提供对 memory/ 下 Markdown 记忆文件的读取、检索和追加记录能力。
"""

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class ComponentMemory:
    """管理元器件、拓扑和标准规范记忆。"""

    CATEGORY_DIRS = {
        "components": "components",
        "circuits": "circuits",
        "standards": "standards",
    }

    def __init__(self, memory_dir: Optional[str] = None):
        if memory_dir is None:
            memory_dir = str(Path(__file__).parent.parent / "memory")
        self.memory_dir = Path(memory_dir)

    def list_entries(self) -> List[Dict]:
        """列出所有记忆文件。"""
        entries = []
        for category, dirname in self.CATEGORY_DIRS.items():
            category_dir = self.memory_dir / dirname
            if not category_dir.exists():
                continue
            for path in sorted(category_dir.glob("*.md")):
                entries.append({
                    "category": category,
                    "id": path.stem,
                    "title": self._read_title(path),
                    "path": str(path),
                })
        return entries

    def read_entry(self, category: str, entry_id: str) -> Dict:
        """读取指定记忆条目。"""
        path = self._entry_path(category, entry_id)
        if not path.exists():
            raise FileNotFoundError(f"记忆条目不存在: {category}/{entry_id}")
        content = path.read_text(encoding="utf-8")
        return {
            "category": category,
            "id": entry_id,
            "title": self._read_title(path),
            "path": str(path),
            "content": content,
        }

    def search(self, query: str, category: Optional[str] = None) -> List[Dict]:
        """按关键词搜索记忆文件。"""
        query_lower = query.lower()
        results = []
        entries = self.list_entries()
        if category:
            entries = [entry for entry in entries if entry["category"] == category]

        for entry in entries:
            path = Path(entry["path"])
            content = path.read_text(encoding="utf-8")
            content_lower = content.lower()
            if query_lower not in content_lower and query_lower not in entry["title"].lower():
                continue
            results.append({
                **entry,
                "matches": content_lower.count(query_lower),
                "excerpt": self._excerpt(content, query),
            })

        results.sort(key=lambda item: item["matches"], reverse=True)
        return results

    def append_note(self, category: str, entry_id: str, note: str, source: str = "manual") -> Dict:
        """向记忆条目追加一条带来源和时间的备注。"""
        path = self._entry_path(category, entry_id)
        if not path.exists():
            raise FileNotFoundError(f"记忆条目不存在: {category}/{entry_id}")

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        block = f"\n\n## 追加记录 - {timestamp}\n\n来源：{source}\n\n{note.strip()}\n"
        with open(path, "a", encoding="utf-8") as f:
            f.write(block)

        return self.read_entry(category, entry_id)

    def summary(self) -> Dict:
        """返回记忆库概览。"""
        entries = self.list_entries()
        by_category = {}
        for entry in entries:
            by_category.setdefault(entry["category"], 0)
            by_category[entry["category"]] += 1
        return {
            "memory_dir": str(self.memory_dir),
            "total_entries": len(entries),
            "by_category": by_category,
            "entries": entries,
        }

    def discover_datasheets(self, documents_dir: Optional[str] = None) -> List[str]:
        """扫描 documents/ 下可解析的规格书文件。"""
        from agents.datasheet_agent import DatasheetAgent

        if documents_dir is None:
            documents_dir = str(self.memory_dir.parent / "documents")

        root = Path(documents_dir)
        if not root.exists():
            return []

        paths = []
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            if path.name.lower() == "readme.md":
                continue
            if path.suffix.lower() in DatasheetAgent.SUPPORTED_SUFFIXES:
                paths.append(str(path))
        return paths

    def auto_populate(
        self,
        documents_dir: Optional[str] = None,
        apply: bool = False,
        report_dir: Optional[str] = None,
    ) -> Dict:
        """解析 documents/ 中的规格书，并按类别写入 memory/。

        默认 dry-run，只返回解析草稿和写入目标；传入 apply=True 才会追加到
        memory/components/*.md，避免在未审核规格书内容时污染记忆库。
        """
        from agents.datasheet_agent import DatasheetAgent
        from agents.memory_agent import MemoryAgent

        documents_path = Path(documents_dir) if documents_dir else self.memory_dir.parent / "documents"
        report_path = None
        paths = self.discover_datasheets(str(documents_path))

        datasheet_agent = DatasheetAgent()
        memory_agent = MemoryAgent(str(self.memory_dir))

        parsed = []
        for path in paths:
            try:
                parsed.append(datasheet_agent.extract(path))
            except Exception as exc:
                parsed.append({
                    "source": path,
                    "filename": Path(path).name,
                    "category": "unknown",
                    "memory_id": "unknown",
                    "model": None,
                    "fields": {},
                    "raw_text_excerpt": "",
                    "reader": {"error": str(exc)},
                    "confidence": 0,
                    "status": "error",
                    "warnings": [str(exc)],
                })

        writes = memory_agent.apply_many(parsed, dry_run=not apply)

        if report_dir is None:
            report_dir = str(self.memory_dir.parent / "output")
        if report_dir:
            output_root = Path(report_dir)
            output_root.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_path = output_root / f"component_memory_auto_populate_{timestamp}.json"
            with open(report_path, "w", encoding="utf-8") as f:
                json.dump({
                    "documents_dir": str(documents_path),
                    "apply": apply,
                    "files_found": len(paths),
                    "parsed": parsed,
                    "writes": writes,
                }, f, indent=2, ensure_ascii=False)

        return {
            "success": True,
            "memory_dir": str(self.memory_dir),
            "documents_dir": str(documents_path),
            "apply": apply,
            "files_found": len(paths),
            "parsed": parsed,
            "writes": writes,
            "report_path": str(report_path) if report_path else None,
        }

    def _entry_path(self, category: str, entry_id: str) -> Path:
        if category not in self.CATEGORY_DIRS:
            raise ValueError(f"未知记忆类别: {category}")
        safe_id = Path(entry_id).stem
        return self.memory_dir / self.CATEGORY_DIRS[category] / f"{safe_id}.md"

    def _read_title(self, path: Path) -> str:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                return line[2:].strip()
        return path.stem

    def _excerpt(self, content: str, query: str, size: int = 80) -> str:
        idx = content.lower().find(query.lower())
        if idx == -1:
            return content[:size].replace("\n", " ")
        start = max(0, idx - size // 2)
        end = min(len(content), idx + len(query) + size // 2)
        return content[start:end].replace("\n", " ")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Manage component memory.")
    cli.add_argument("--memory", default=None, help="memory directory")
    cli.add_argument("--documents", default=None, help="documents directory")
    cli.add_argument("--auto-populate", action="store_true", help="scan documents and parse datasheets")
    cli.add_argument("--apply", action="store_true", help="append parsed drafts into memory")
    cli.add_argument("--report-dir", default=None, help="directory for JSON reports")
    args = cli.parse_args()

    memory = ComponentMemory(args.memory)
    if args.auto_populate:
        print(json.dumps(
            memory.auto_populate(
                documents_dir=args.documents,
                apply=args.apply,
                report_dir=args.report_dir,
            ),
            indent=2,
            ensure_ascii=False,
        ))
    else:
        print(json.dumps(memory.summary(), indent=2, ensure_ascii=False))

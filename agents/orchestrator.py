"""Agent主调度器。"""

import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from agents.datasheet_agent import DatasheetAgent
from agents.memory_agent import MemoryAgent


class Orchestrator:
    """扫描documents，解析规格书，写入memory。"""

    def __init__(self, documents_dir: str = None, output_dir: str = None):
        root = Path(__file__).parent.parent
        self.documents_dir = Path(documents_dir) if documents_dir else root / "documents"
        self.output_dir = Path(output_dir) if output_dir else root / "output"
        self.datasheet_agent = DatasheetAgent()
        self.memory_agent = MemoryAgent()

    def scan_documents(self) -> List[str]:
        """扫描可处理的规格书文件。"""
        if not self.documents_dir.exists():
            return []
        paths = []
        for path in sorted(self.documents_dir.rglob("*")):
            if path.is_file() and path.suffix.lower() in self.datasheet_agent.SUPPORTED_SUFFIXES:
                if path.name.lower() == "readme.md":
                    continue
                paths.append(str(path))
        return paths

    def run(self, dry_run: bool = True) -> Dict:
        """执行完整流程。默认dry-run，避免未经审核直接污染记忆。"""
        paths = self.scan_documents()
        results = self.datasheet_agent.extract_many(paths)
        writes = self.memory_agent.apply_many(results, dry_run=dry_run)
        report_path = self._save_report(results)
        return {
            "documents_dir": str(self.documents_dir),
            "dry_run": dry_run,
            "files_found": len(paths),
            "parsed": results,
            "writes": writes,
            "report_path": report_path,
        }

    def _save_report(self, results: List[Dict]) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = self.output_dir / f"datasheet_parse_report_{timestamp}.json"
        return self.memory_agent.save_report(results, str(report_path))


def main() -> None:
    parser = argparse.ArgumentParser(description="Scan documents and update component memory.")
    parser.add_argument("--documents", default=None, help="documents directory")
    parser.add_argument("--apply", action="store_true", help="write extracted drafts into memory")
    args = parser.parse_args()

    orchestrator = Orchestrator(documents_dir=args.documents)
    result = orchestrator.run(dry_run=not args.apply)
    print(f"files_found={result['files_found']}")
    print(f"report_path={result['report_path']}")
    if not args.apply:
        print("dry_run=true; use --apply to append drafts into memory")


if __name__ == "__main__":
    main()

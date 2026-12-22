import argparse
import json
from pathlib import Path

from . import config, dataset, evaluate, label_studio, pipeline, split
from .schemas import SCHEMAS
from .utils import write_json


def main() -> None:
    parser = argparse.ArgumentParser(prog="invoice")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("download", "split", "validate-split", "validate", "schemas", "ls-export"):
        sub.add_parser(name)
    for name in ("run", "evaluate"):
        p = sub.add_parser(name)
        p.add_argument("split", choices=["development", "test"])
        p.add_argument("system", choices=["baseline", "final"])
    sub.add_parser("ls-import").add_argument("export", type=Path)
    args = parser.parse_args()

    if args.command == "download":
        print(len(dataset.download()), "downloads failed")
    elif args.command == "split":
        split.create(dataset.labeled_ids())
        print("Split written. COMMIT data/manifest and artifacts/split_metadata.json now.")
    elif args.command == "validate-split":
        found = split.problems(split.load(), dataset.labeled_ids())
        print("\n".join(found) or "Split OK")
        raise SystemExit(bool(found))
    elif args.command == "validate":
        found = pipeline.validate()
        print("\n".join(found) or "Outputs OK")
        raise SystemExit(bool(found))
    elif args.command == "schemas":
        for name, model in SCHEMAS.items():
            write_json(config.ROOT / "schemas" / f"{name}.schema.json", model.model_json_schema())
        (config.ROOT / "label_studio" / "labeling_config.xml").write_text(label_studio.labeling_config())
    elif args.command == "run":
        print(json.dumps(pipeline.run(args.split, args.system), indent=2))
    elif args.command == "evaluate":
        print(json.dumps(evaluate.evaluate(args.split, args.system)["overall_micro"], indent=2))
    elif args.command == "ls-export":
        print(label_studio.export_tasks(), "tasks written")
    elif args.command == "ls-import":
        print(label_studio.import_reviews(args.export), "review changes written")

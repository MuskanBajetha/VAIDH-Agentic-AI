"""Evaluator-only replay of one genuine saved output; never an LLM execution."""
import argparse,json
from pathlib import Path

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--result',type=Path,required=True);parser.add_argument('input',type=Path);args=parser.parse_args()
    incoming=json.loads(args.input.read_text(encoding='utf-8-sig'));saved=json.loads((args.result.parent/'input.json').read_text(encoding='utf-8-sig'))
    if incoming!=saved:raise SystemExit('Saved output belongs to a different input. No output replayed.')
    result=json.loads(args.result.read_text(encoding='utf-8-sig'));print(json.dumps(result,ensure_ascii=True))
if __name__=='__main__':main()

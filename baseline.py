import json, sys
from pathlib import Path
from vaidh.runner import common
if __name__=='__main__':
    case=json.loads(Path(sys.argv[-1]).read_text(encoding='utf-8'))
    print(json.dumps(common(case,orchestration='single',memory='recent',prompt='static'),ensure_ascii=True))

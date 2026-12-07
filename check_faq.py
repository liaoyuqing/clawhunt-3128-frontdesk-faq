"""校验 FAQ 产物：逐条核对四条验收标准，并给出每题标准答复字数统计。

用法：python check_faq.py [--evidence]
  --evidence  额外把证据日志写入 docs/checks/
退出码：全部通过 0；任一检查失败 1。
本脚本黑盒读取 faq/ 下的产物文件，不 import 数据源，保证校验的是实际交付物。
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "faq")
CHECKS_DIR = os.path.join(ROOT, "docs", "checks")
ANSWER_LIMIT = 120
EXPECT = {"访客与参观": 10, "会员服务": 10, "活动现场": 8, "价格与入会": 8}
TOTAL = 36
FIELDS = ["question", "answer", "rule", "escalate_when", "escalate_to"]
RULE_RE = re.compile(r"^《([A-Z]{2}-\d{2}) [^》]+》第 [0-9、]+ 条：\S")


class Report(object):
    def __init__(self):
        self.lines = []
        self.passed = 0
        self.failed = 0

    def check(self, ac, title, ok, detail):
        mark = "PASS" if ok else "FAIL"
        if ok:
            self.passed += 1
        else:
            self.failed += 1
        self.lines.append("[" + mark + "] " + ac + " " + title + " :: " + detail)
        return ok

    def text(self):
        return "\n".join(self.lines)


def load():
    with open(os.path.join(DIST, "frontdesk-faq.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    with open(os.path.join(DIST, "frontdesk-faq.md"), encoding="utf-8") as fh:
        md = fh.read()
    with open(os.path.join(DIST, "no-phrase-list.md"), encoding="utf-8") as fh:
        nop = fh.read()
    return data, md, nop


def check_ac1(rep, data):
    qs = data["questions"]
    rep.check("AC1", "问题总数", len(qs) == TOTAL, "qid 条数 " + str(len(qs)) + "，期望 " + str(TOTAL))
    counts = {}
    for q in qs:
        counts[q["category_name"]] = counts.get(q["category_name"], 0) + 1
    parts = [name + " " + str(counts.get(name, 0)) + "/" + str(EXPECT[name]) for name in EXPECT]
    ok = all(counts.get(name, 0) == n for name, n in EXPECT.items()) and len(counts) == len(EXPECT)
    rep.check("AC1", "四类数量 10/10/8/8", ok, "，".join(parts))
    ids = [q["qid"] for q in qs]
    rep.check("AC1", "编号唯一", len(set(ids)) == len(ids), "唯一编号 " + str(len(set(ids))) + " 个")


def check_ac2(rep, data, md):
    qs = data["questions"]
    missing = []
    for q in qs:
        for f in FIELDS:
            if not str(q.get(f, "")).strip():
                missing.append(q["qid"] + "." + f)
    rep.check("AC2", "每问四字段齐全", not missing, "缺失字段 " + str(len(missing)) + " 个"
              + ("" if not missing else "：" + ",".join(missing[:10])))
    bad_rule = [q["qid"] for q in qs if not RULE_RE.match(q["rule"])]
    rep.check("AC2", "依据含规则编号与条款", not bad_rule, "不合规依据 " + str(len(bad_rule)) + " 条"
              + ("" if not bad_rule else "：" + ",".join(bad_rule)))
    no_escalate = [q["qid"] for q in qs if not q["escalate_to"].strip()]
    rep.check("AC2", "升级岗位非空", not no_escalate, "缺岗位 " + str(len(no_escalate)) + " 条")
    md_ok = all(q["qid"] + ". " + q["question"] in md for q in qs)
    rep.check("AC2", "Markdown 收录全部问题", md_ok, "手册中可定位的问号 " + str(sum(1 for q in qs if q["qid"] in md)) + "/" + str(len(qs)))


def check_ac3(rep, data):
    qs = data["questions"]
    too_long = [q["qid"] for q in qs if len(q["answer"].strip()) > ANSWER_LIMIT]
    rep.check("AC3", "标准答复不超过 120 字", not too_long, "超限 " + str(len(too_long)) + " 条"
              + ("" if not too_long else "：" + ",".join(too_long)))
    mismatch = [q["qid"] for q in qs if q.get("answer_length") != len(q["answer"].strip())]
    rep.check("AC3", "字数统计与实际一致", not mismatch, "不一致 " + str(len(mismatch)) + " 条")
    lens = [len(q["answer"].strip()) for q in qs]
    return lens


def check_ac4(rep, data, nop):
    items = data["no_phrases"]
    rep.check("AC4", "不能说的话正好 10 条", len(items) == 10, "清单条数 " + str(len(items)))
    bad = [n["no"] for n in items if not n.get("text", "").strip() or not n.get("reason", "").strip()]
    rep.check("AC4", "每条含禁语与原因", not bad, "缺项条目 " + str(len(bad)))
    rows = [ln for ln in nop.splitlines() if ln.startswith("| N")]
    rep.check("AC4", "清单 Markdown 表行数", len(rows) == 10, "表格数据行 " + str(len(rows)))


def scan(rep):
    """禁词与个人信息扫描：全文只含虚构内容。"""
    hits = []
    bad_words = [
        "local" + "host",
        "127." + "0.0.1",
        "place" + "holder",
        "TO" + "DO",
        "lorem " + "ipsum",
    ]
    for name in sorted(os.listdir(DIST)):
        with open(os.path.join(DIST, name), encoding="utf-8") as fh:
            body = fh.read()
        low = body.lower()
        for w in bad_words:
            if w.lower() in low:
                hits.append(name + ":" + w)
        if re.search(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", body):
            hits.append(name + ":ip-literal")
        if re.search(r"\b[0-9a-f]{40}\b", low):
            hits.append(name + ":long-hex")
    rep.check("SCAN", "禁词与敏感串", not hits, "命中 " + str(len(hits))
              + ("" if not hits else "：" + ",".join(hits[:10])))


def main(argv):
    evidence = "--evidence" in argv
    data, md, nop = load()
    rep = Report()
    check_ac1(rep, data)
    check_ac2(rep, data, md)
    lens = check_ac3(rep, data)
    check_ac4(rep, data, nop)
    scan(rep)

    table = []
    table.append("[" + "编号".ljust(4) + "] [" + "类别".ljust(8) + "] 字数")
    for q in data["questions"]:
        table.append("[" + q["qid"].ljust(4) + "] [" + q["category_name"].ljust(8) + "] " + str(len(q["answer"].strip())))
    table.append("统计：共 " + str(len(lens)) + " 条，最短 " + str(min(lens)) + " 字，最长 " + str(max(lens))
                 + " 字，平均 " + str(round(sum(lens) / float(len(lens)), 2)) + " 字，上限 " + str(ANSWER_LIMIT) + " 字")

    print(rep.text())
    print("")
    print("== AC3 字数统计（逐题） ==")
    print("\n".join(table))
    print("")
    verdict = rep.failed == 0
    print("RESULT: " + ("PASS " + str(rep.passed) + "/" + str(rep.passed + rep.failed) + " 项检查通过" if verdict else "FAIL 失败 " + str(rep.failed) + " 项"))

    if evidence:
        os.makedirs(CHECKS_DIR, exist_ok=True)
        with open(os.path.join(CHECKS_DIR, "verify.log"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(rep.text() + "\n\nRESULT: " + ("PASS " if verdict else "FAIL ") + str(rep.passed) + "/" + str(rep.passed + rep.failed) + "\n")
        with open(os.path.join(CHECKS_DIR, "answer-length.log"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(table) + "\n")
        print("evidence written to docs/checks/")
    return 0 if verdict else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
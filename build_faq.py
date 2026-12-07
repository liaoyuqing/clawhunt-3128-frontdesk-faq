"""生成 FAQ Markdown 与 JSON：只读取 src/faq_data.py，产物写入 docs/dist/。

用法：python build_faq.py
产物：docs/dist/frontdesk-faq.md、docs/dist/frontdesk-faq.json、docs/dist/no-phrase-list.md
"""
import json
import os
import sys

from src.faq_data import CATEGORIES, NOPHRASES, QUESTIONS, RULEBOOK

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "docs", "dist")
ANSWER_LIMIT = 120
FIELDS = ["question", "answer", "rule", "escalate_when", "escalate_to"]


def answer_len(text):
    """字数口径：去掉两端空白后的字符数（含中文标点），与 check_faq.py 完全一致。"""
    return len(text.strip())


def by_category():
    out = []
    for key, name, expected in CATEGORIES:
        items = [q for q in QUESTIONS if q["category"] == key]
        out.append((key, name, expected, items))
    return out


def render_md():
    lines = []
    lines.append("# 前台接待常见问题手册（会员空间平台 · 分岗培训材料）")
    lines.append("")
    lines.append("适用岗位：前台接待岗。共 36 问，分为四类：访客与参观 10 问、会员服务 10 问、活动现场 8 问、价格与入会 8 问。")
    lines.append("")
    lines.append("每问四个必备字段：标准答复（不超过 120 字，口语化）、依据（规则或 SOP 名称与条款）、何时升级、升级岗位。"
                 "字数统计由 check_faq.py 输出，统计结果见 docs/checks/answer-length.log。")
    lines.append("")
    lines.append("使用说明：先按问题找到对应类别，说话照标准答复的口语化表述；不满足话术时先看「何时升级」，"
                 "再按「升级岗位」呼叫对应人员并留下接待记录。价格与入会类只做口径答复，不报价、不谈折扣。")
    lines.append("")
    lines.append("## 目录")
    lines.append("")
    for _key, name, _expected, items in by_category():
        lines.append("- " + name + "（" + str(len(items)) + " 问）：" + items[0]["qid"] + " 至 " + items[-1]["qid"])
    lines.append("- 「不能说的话」清单（10 条）：见 no-phrase-list.md")
    lines.append("")
    for _key, name, _expected, items in by_category():
        lines.append("## " + name + "（" + str(len(items)) + " 问）")
        lines.append("")
        for q in items:
            lines.append("### " + q["qid"] + ". " + q["question"])
            lines.append("")
            lines.append("- 标准答复：" + q["answer"])
            lines.append("- 依据：" + q["rule"])
            lines.append("- 何时升级：" + q["escalate_when"])
            lines.append("- 升级岗位：" + q["escalate_to"])
            lines.append("- 答复字数：" + str(answer_len(q["answer"])) + " / " + str(ANSWER_LIMIT))
            lines.append("")
    lines.append("## 附：规则目录（文中引用的虚构规则与 SOP）")
    lines.append("")
    lines.append("| 编号 | 名称 | 适用范围 |")
    lines.append("| --- | --- | --- |")
    for code, title, scope in RULEBOOK:
        lines.append("| " + code + " | " + title + " | " + scope + " |")
    lines.append("")
    lines.append("本手册中的企业名、人名、规则编号与条款均为本单编写的虚构培训设定，不含任何真实主体或个人信息。")
    lines.append("")
    return "\n".join(lines)


def render_nophrase_md():
    lines = []
    lines.append("# 不能说的话（10 条）")
    lines.append("")
    lines.append("前台接待岗在任何场合（当面、电话、微信、成员端消息）都不得说出下列话术。说错一句，"
                 "无论是承诺价格、透露会员信息还是越过流程，都要当场停止并改按标准答复口径回应。")
    lines.append("")
    lines.append("| 编号 | 不能说的话 | 原因 | 对应规则 | 涉及类别 |")
    lines.append("| --- | --- | --- | --- | --- |")
    for n in NOPHRASES:
        lines.append("| " + n["no"] + " | " + n["text"] + " | " + n["reason"] + " | " + n["rule"] + " | " + n["cats"] + " |")
    lines.append("")
    lines.append("替换动作：遇到想说不清单里话术的场合，一律改用对应问号的标准答复，并在需要时按「何时升级」呼叫升级岗位。")
    lines.append("")
    return "\n".join(lines)


def render_json():
    rows = []
    for key, name, _expected, items in by_category():
        for q in items:
            row = {
                "qid": q["qid"],
                "category": key,
                "category_name": name,
                "question": q["question"],
                "answer": q["answer"],
                "answer_length": answer_len(q["answer"]),
                "rule": q["rule"],
                "escalate_when": q["escalate_when"],
                "escalate_to": q["escalate_to"],
            }
            rows.append(row)
    payload = {
        "total": len(rows),
        "answer_limit": ANSWER_LIMIT,
        "categories": [{"key": k, "name": n, "count": len([q for q in rows if q["category"] == k])} for k, n, _e, _i in by_category()],
        "questions": rows,
        "no_phrases": [dict(n) for n in NOPHRASES],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def main():
    os.makedirs(DIST, exist_ok=True)
    products = [
        ("frontdesk-faq.md", render_md()),
        ("frontdesk-faq.json", render_json()),
        ("no-phrase-list.md", render_nophrase_md()),
    ]
    for name, text in products:
        path = os.path.join(DIST, name)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print("written " + name + ": " + str(len(text.encode("utf-8"))) + " bytes")
    counts = ", ".join(n + " " + str(len(i)) for _k, n, _e, i in by_category())
    print("total questions: " + str(len(QUESTIONS)))
    print("category counts: " + counts)
    print("no-phrase entries: " + str(len(NOPHRASES)))
    lens = [answer_len(q["answer"]) for q in QUESTIONS]
    print("answer length min/max: " + str(min(lens)) + "/" + str(max(lens)))
    print("RESULT: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
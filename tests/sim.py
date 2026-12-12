"""Play the dummy pupils of the TEST class from the command line (for testing).

Run from the project folder:  python tests/sim.py <command>
  choose            every TEST pupil except Eilidh picks a prompt (Iain stays absent)
  write             they each write a short piece with some mistakes
  proofread         they each tag mistakes in the piece they review, and send it
  correct           they each fix or reject every highlight, and submit
  status            print the lesson state
  reset             end any open TEST lesson
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sgriobh_app import lesson as L  # noqa: E402
from sgriobh_app.db import one, q  # noqa: E402

SKIP = {"Eilidh", "Iain"}  # Eilidh is driven in the browser; Iain is absent
TEXTS = {
    "Calum": "an toiseach, chaidh mi dhan chladach. bha e brèagha, chunnaic mi ròn\nAn uairsin, dh'ith sinn ceapairean, briosgaidean agus ubhal. \"Seall!\" dh'èigh Mòrag.",
    "Mòrag": "An toiseach chaidh mi dhan sgoil Bha dràgon anns an talla. \"Dè tha thu a' dèanamh?\" dh'fhaighnich mi. Mu dheireadh, dh'fhalbh e.",
    "Ruairidh": "Tha ceathrar anns an teaghlach agam. tha mo mhàthair, m' athair, mo phiuthar agus mise ann, An uairsin tha cù againn.",
    "Seonag": "Air Disathairne chaidh sinn gu glaschu. An toiseach, cheannaich mi leabhar, peann agus pàipear. \"Tha seo math!\" thuirt mo bhràthair.",
}


def tl():
    cls = one("select * from classes where class_code = 'TEST01'")
    return cls, L.active_lesson(cls["id"])


def pupils(cls):
    return [p for p in q("select * from pupils where class_id = %s order by first_name", (cls["id"],)) if p["first_name"] not in SKIP]


def main(cmd: str) -> None:
    cls, lesson = tl()
    if cmd == "reset":
        q("update lessons set stage = 'ended' where class_id = %s and stage <> 'ended'", (cls["id"],))
        return print("ended")
    assert lesson, "no open lesson"
    if cmd == "choose":
        ps = L.prompts(lesson["id"])
        for i, p in enumerate(pupils(cls)):
            if p["first_name"] == "Ruairidh":
                L.choose(lesson, p["id"], own_title="Mo theaghlach-sa")
            else:
                L.choose(lesson, p["id"], prompt_id=ps[i % len(ps)]["id"])
    elif cmd == "write":
        for p in pupils(cls):
            pc = L.ensure_piece(lesson, p["id"])
            text = TEXTS[p["first_name"]]
            deltas = [{"id": k + 1, "t": 1_700_000_000_000 + k * 400, "pos": k, "ins": ch, "del": 0} for k, ch in enumerate(text)]
            ok, _ = L.save_draft(pc["id"], text, None, deltas)
            print(p["first_name"], "saved" if ok else "REFUSED")
    elif cmd == "proofread":
        tags = {t["label"]: t["id"] for t in L.lesson_tags(lesson)}
        for p in pupils(cls):
            pc = L.piece_for(lesson["id"], p["id"])
            rv = L.review_by(pc["id"]) if pc else None
            if not rv or rv["submitted_at"]:
                continue
            target = one("select draft_text from pieces where id = %s", (rv["target_piece_id"],))["draft_text"]
            hls = []
            first = target.split()[0]
            if first[0].islower():
                hls.append({"start": 0, "end": len(first), "tag_id": tags["Litir mhòr"]})
            i = target.find("sgoil Bha")
            if i >= 0:
                hls.append({"start": i, "end": i + 5, "tag_id": tags["Stad-phuing"]})
            L.save_highlights(rv["id"], hls, target)
            L.submit_review(rv, not hls)
            print(p["first_name"], "tagged", len(hls))
    elif cmd == "correct":
        for p in pupils(cls):
            pc = L.piece_for(lesson["id"], p["id"])
            rv = L.review_of(pc["id"]) if pc else None
            if not rv:
                continue
            items = []
            for h in L.highlights(rv["id"]):
                if h["quote"][0].islower():
                    items.append({"id": h["id"], "response": "fixed", "edit_start": h["start"], "edit_end": h["end"],
                                  "replacement": h["quote"][0].upper() + h["quote"][1:]})
                else:
                    items.append({"id": h["id"], "response": "not_wrong"})
            L.save_responses(rv["id"], items)
            print(p["first_name"], "finished", L.finish_correction(pc["id"]))
    elif cmd == "status":
        print("stage:", lesson["stage"], "paused:", lesson["paused"])
        for r in q(f"""select pu.first_name, p.anon_name, p.locked_at is not null as locked, p.submitted_at is not null as done,
                        p.extra_time_s, {L.END_SQL} as ends, length(p.draft_text) as len, p.final_text
                     from pieces p join pupils pu on pu.id = p.pupil_id join lessons l on l.id = p.lesson_id
                     where p.lesson_id = %s order by 1""", (lesson["id"],)):
            print(r)
        for c in L.circle(lesson["id"]):
            print("  ", c["reviewer_name"], "->", c["target_name"], "sent" if c["submitted_at"] else "")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "status")

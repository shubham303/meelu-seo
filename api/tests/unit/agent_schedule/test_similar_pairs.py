from src.agent_schedule.checks import similar_pairs


def match(chunk, page, other, text="shared words"):
    return {"chunk_id": chunk, "page_id": page, "other_page": other, "text": text}


def test_pairs_need_half_of_one_page_to_overlap():
    matches = [
        match("a1", "A", "B", "same intro"),
        match("a2", "A", "B", "same steps"),
        match("b1", "B", "A", "same intro"),
        match("c1", "C", "D"),
    ]
    pairs = similar_pairs(matches, {"A": 2, "B": 4, "C": 4, "D": 4})
    assert [(p.a, p.b) for p in pairs] == [("A", "B")]
    assert pairs[0].a_share == 1.0
    assert pairs[0].b_share == 0.25
    assert pairs[0].shared == ["same intro", "same steps"]


def test_blocks_repeated_on_many_pages_do_not_count():
    signup = [match("s1", "A", other) for other in ("B", "C", "D")]
    pairs = similar_pairs([*signup, match("b1", "B", "A")], {"A": 2, "B": 3, "C": 1, "D": 1})
    assert pairs == []

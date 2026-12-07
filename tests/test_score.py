from tvc.score import talk_score, capex_score, score, scores, load, TALK_POINTS, CAPEX_POINTS


def test_point_tables_add_to_100():
    assert sum(TALK_POINTS.values()) == 100
    assert sum(CAPEX_POINTS.values()) == 100


def test_strongest_possible_talk_is_100():
    t = {"net_zero_year": 2040, "scope": "includes_scope3", "status": "firm",
         "interim": "x", "interim_kind": "absolute"}
    assert talk_score(t)[0] == 100


def test_intensity_interim_scores_below_absolute():
    base = {"net_zero_year": 2050, "scope": "scope12", "status": "firm", "interim": "x"}
    a = talk_score({**base, "interim_kind": "absolute"})[0]
    i = talk_score({**base, "interim_kind": "intensity"})[0]
    assert a > i


def test_share_is_capped():
    s = {"pct_low_carbon": 94, "fossil_growth": None, "weakened": None}
    assert capex_score(s)[0] == 100


def test_no_split_means_no_gap():
    c = {"id": "x", "name": "X", "sector": "s",
         "talk": {"net_zero_year": 2050, "scope": "scope1", "status": "firm"},
         "spend": {"pct_low_carbon": None, "fossil_growth": "more gas", "weakened": None}}
    r = score(c)
    assert r["gap"] is None and not r["checkable"]


def test_every_company_has_a_source_and_quote():
    for c in load()["companies"]:
        assert c["sources"] and all(s["url"].startswith("https://") for s in c["sources"])
        assert c["quotes"], c["id"]


def test_ranking_puts_unscored_last():
    rows = scores()
    seen_none = False
    for r in rows:
        if r["gap"] is None:
            seen_none = True
        else:
            assert not seen_none

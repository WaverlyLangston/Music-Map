from musicmap.venuesite.extract import norm_status


def test_schema_org_rescheduled_is_the_new_date():
    assert norm_status("https://schema.org/EventRescheduled")[0] == "scheduled"
    assert norm_status("EventRescheduled")[0] == "scheduled"
    assert norm_status("EventPostponed")[0] == "postponed"
    assert norm_status("POSTPONED Dark Disco")[0] == "postponed"
    assert norm_status("rescheduled, new date to come")[0] == "postponed"

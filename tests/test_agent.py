from app.agent import classify_intent, lead_score


def test_mandatory_scenario_intents():
    assert classify_intent("I'm interested but need time to decide") == 'undecided'
    assert classify_intent("How do you compare with HubSpot?") == 'competitor_comparison'
    assert classify_intent("Can you give me a discount?") == 'objection'
    assert classify_intent("Please stop messaging me") == 'opt_out'
    assert classify_intent("I want to buy today") == 'purchase_intent'


def test_lead_score_is_bounded():
    lead={'need':'pipeline reporting','budget':50,'timeline':'this month'}
    assert 0 <= lead_score(lead,'purchase_intent') <= 100


def test_human_escalation_intent():
    assert classify_intent("Can you confirm your SOC 2 security audit?") == 'human_escalation'

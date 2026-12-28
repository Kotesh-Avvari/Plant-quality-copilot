from copilot_v2 import ask, retrieve
def test_torque(): assert 'SOP-06' in ask('What to do when torque fails?')['answer']
def test_guardrail(): assert 'Not in SOPs' in ask('What is salary policy?')['answer']
def test_retrieve(): assert retrieve('scratch defects')[0][0].startswith('SOP-01')

if __name__ == "__main__":
    test_torque(); test_guardrail(); test_retrieve()
    print("copilot tests OK (3/3)")

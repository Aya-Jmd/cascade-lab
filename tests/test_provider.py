import pytest

from cascade.antinuous import Antinuous, SwarmProvider, substitute, unpack


def test_mcp_mapping_is_json_substitution_not_evaluation():
    literal='$(do-not-execute)'
    assert substitute({'task':'$prompt','model':'$model','nested':['$run_id']},{'prompt':literal,'model':'m','run_id':7})=={'task':literal,'model':'m','nested':[7]}


def test_unknown_tool_names_fail_before_submission():
    class Client:
        def tools(self):return [{'name':'actual_tool'}]
    with pytest.raises(ValueError,match='not advertised'):
        SwarmProvider(Client(),{'submit':{'tool':'invented'},'status':{},'results':{}})


def test_provider_poll_and_json_text_rows():
    class Client:
        def __init__(self): self.calls=[]
        def tools(self):return [{'name':n} for n in ['launch','status','read']]
        def call(self,name,args):
            self.calls.append((name,args))
            value={'launch':{'run':{'id':'abc'}},'status':{'state':'done'},'read':{'rows':'[{"decision_id":"x"}]'}}[name]
            return {'structuredContent':value}
    c=Client()
    config={'submit':{'tool':'launch','arguments':{'task':'$prompt','model':'$model'}},'run_id_path':'run.id','status':{'tool':'status','arguments':{'id':'$run_id'}},'status_path':'state','complete_states':['done'],'results':{'tool':'read','arguments':{'id':'$run_id'}},'rows_path':'rows'}
    provider=SwarmProvider(c,config)
    assert provider.run('prompt','model')==[{'decision_id':'x'}]
    assert c.calls==[('launch',{'task':'prompt','model':'model'}),('status',{'id':'abc'}),('read',{'id':'abc'})]
    assert len(provider.raw)==1


def test_unstructured_vendor_prose_is_not_silently_parsed():
    with pytest.raises(ValueError,match='not structured JSON'):
        unpack({'content':[{'type':'text','text':'Here is an undocumented prose response.'}]})

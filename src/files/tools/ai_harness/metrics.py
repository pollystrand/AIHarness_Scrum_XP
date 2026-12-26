#!/usr/bin/env python3
"""Local task metrics, Python 3.11+; records observations, not proof of agent behavior."""
from __future__ import annotations
import argparse
from datetime import datetime
import json
import math
from pathlib import Path
import re
import statistics
import sys
import tempfile

SCHEMA = 1
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z')
ROLES = {'analyst','architect','developer','reviewer','security','qa','ux-reviewer','release-reviewer','other'}
STATUS = {'PASS','FAIL','NOT RUN','NOT APPLICABLE'}
REASONS = {'not_observed','not_available','not_applicable','not_permitted'}
NUMBERS = {'human_corrections','review_rework','recurrences','post_release_defects','tokens'}
OBSERVATIONS = NUMBERS | {'started_at','ended_at','agent_roles','review_findings','test_results','cost','recurrence_ids'}
# Optional additions (still schema 1): absent in older records, null when unmeasured in new ones.
OPTIONAL_COUNTS = {'input_tokens','output_tokens','child_agents'}
FIELDS = OBSERVATIONS | {'schema','task_id','kind','level','cohort','completion','retrospective','improvement_ids','improvement_phases','unknown_reasons'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def exact_int(value):
    return type(value) is int and value >= 0


def identifier(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def ids(value, prefix):
    return (isinstance(value, list) and all(identifier(v) and v.startswith(prefix) for v in value)
            and len(set(value)) == len(value))


def timestamp(value):
    require(isinstance(value, str), 'timestamp must be an ISO-8601 string with offset')
    t = datetime.fromisoformat(value)
    require(t.tzinfo is not None and t.utcoffset() is not None and 'T' in value, 'timestamp requires time and offset')
    return t


def validate(data):
    require(type(data) is dict and FIELDS <= set(data) <= FIELDS | OPTIONAL_COUNTS, 'record fields differ from schema v1')
    for k in OPTIONAL_COUNTS & set(data):
        require(data[k] is None or exact_int(data[k]), f'{k} must be a nonnegative integer or null')
    require(type(data['schema']) is int and data['schema'] == SCHEMA, 'unsupported schema')
    require(identifier(data['task_id']), 'invalid task id')
    require(data['kind'] in {'feature','bug','refactor','docs','other'}, 'invalid kind')
    require(type(data['level']) is int and 0 <= data['level'] <= 3, 'invalid level')
    require(data['cohort'] in {'normal','baseline','harness'}, 'invalid cohort')
    require(data['completion'] in {'complete','incomplete','blocked','interrupted'}, 'invalid completion')
    for k in NUMBERS:
        require(data[k] is None or exact_int(data[k]), f'{k} must be a nonnegative integer or null')
    start, end = (timestamp(data[k]) if data[k] is not None else None for k in ('started_at','ended_at'))
    require(not (start and end) or end >= start, 'ended_at precedes started_at')
    roles = data['agent_roles']
    require(roles is None or (isinstance(roles,list) and all(isinstance(v,str) and v in ROLES for v in roles)), 'invalid agent roles')
    for field, keys in (('review_findings', {'P0','P1','P2','P3'}), ('test_results', STATUS)):
        counts = data[field]
        require(counts is None or (type(counts) is dict and set(counts)==keys and all(exact_int(v) for v in counts.values())), f'invalid {field}')
    cost = data['cost']
    if cost is not None:
        require(type(cost) is dict and set(cost)=={'amount','currency'}, 'invalid cost fields')
        amount, currency = cost['amount'], cost['currency']
        require(type(amount) in (int,float) and math.isfinite(amount) and amount >= 0, 'invalid cost amount')
        require(isinstance(currency,str) and re.fullmatch('[A-Z]{3}', currency), 'invalid cost currency')
    require(data['recurrence_ids'] is None or ids(data['recurrence_ids'],'LL-'), 'invalid recurrence ids')
    if data['recurrences'] is not None and data['recurrence_ids'] is not None:
        require(data['recurrences'] >= len(data['recurrence_ids']), 'recurrences smaller than unique ids')
    require(ids(data['improvement_ids'],'IMP-'), 'invalid improvement ids')
    phases=data['improvement_phases']
    require(type(phases) is dict and set(phases)==set(data['improvement_ids']) and
            all(isinstance(v,str) and v in {'before','after','candidate','unknown'} for v in phases.values()), 'invalid improvement phases')
    retro = data['retrospective']
    require(type(retro) is dict and set(retro)=={'status','lesson_ids','improvement_ids'}, 'invalid retrospective fields')
    require(retro['status'] in {'completed','none','not_run'}, 'invalid retrospective status')
    require(ids(retro['lesson_ids'],'LL-') and ids(retro['improvement_ids'],'IMP-'), 'invalid retrospective ids')
    require(set(retro['improvement_ids']) <= set(data['improvement_ids']), 'retrospective improvement ids not linked')
    if retro['status'] in {'none','not_run'}:
        require(not retro['lesson_ids'] and not retro['improvement_ids'], 'none/not_run cannot claim new findings')
    reasons=data['unknown_reasons']
    require(type(reasons) is dict and set(reasons)=={k for k in OBSERVATIONS | (OPTIONAL_COUNTS & set(data)) if data[k] is None}, 'unknown_reasons must cover exactly the null observations')
    require(all(isinstance(v,str) and v in REASONS for v in reasons.values()), 'invalid unknown reason')
    return data


def template(task_id):
    return {'schema':SCHEMA,'task_id':task_id,'kind':'other','level':0,'cohort':'normal','completion':'incomplete',
            **{k:None for k in sorted(OBSERVATIONS | OPTIONAL_COUNTS)}, 'retrospective':{'status':'not_run','lesson_ids':[],'improvement_ids':[]},
            'improvement_ids':[],'improvement_phases':{},'unknown_reasons':{k:'not_observed' for k in sorted(OBSERVATIONS | OPTIONAL_COUNTS)}}


def json_object(value):
    def unique(pairs):
        result={}
        for key,val in pairs:
            require(key not in result, 'duplicate JSON key')
            result[key]=val
        return result
    obj=json.loads(value, object_pairs_hook=unique)
    require(type(obj) is dict, 'expected JSON object')
    return obj


def quick_data(task_id, kind, level, cohort, completion, retrospective,
               observations, unknown_reasons, lesson_ids, improvement_ids):
    # Expand a small observed subset to the existing v1 format. Omitted values remain null.
    require(type(observations) is dict and set(observations)<=OBSERVATIONS | OPTIONAL_COUNTS, 'unknown observation key')
    require(type(unknown_reasons) is dict and set(unknown_reasons)<=OBSERVATIONS | OPTIONAL_COUNTS, 'unknown reason key')
    data=template(task_id)
    data.update(observations)
    data.update(kind=kind,level=level,cohort=cohort,completion=completion)
    data['unknown_reasons']={k:unknown_reasons.get(k,'not_observed') for k in OBSERVATIONS | OPTIONAL_COUNTS if data[k] is None}
    require(set(unknown_reasons)<=set(data['unknown_reasons']), 'reason given for observed value')
    data['retrospective']={'status':retrospective,'lesson_ids':lesson_ids,'improvement_ids':improvement_ids}
    data['improvement_ids']=improvement_ids
    data['improvement_phases']={i:'candidate' for i in improvement_ids}
    return validate(data)


def load(path):
    require(path.is_file() and not path.is_symlink(), 'record must be a regular nonsymlink file')
    require(path.stat().st_size <= 65536, 'record exceeds size limit')
    def unique(pairs):
        result={}
        for k,v in pairs:
            require(k not in result, 'duplicate JSON key')
            result[k]=v
        return result
    return validate(json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique))


def clean_dir(directory):
    directory=directory.absolute()
    require(not any(p.is_symlink() for p in (directory,*directory.parents)), 'symlink directory not allowed')
    return directory


def record(directory, data, replace=False):
    validate(data)
    directory=clean_dir(directory)
    directory.mkdir(parents=True,exist_ok=True)
    path=directory / (data['task_id']+'.json')
    body=json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if replace:
        require(load(path)['task_id']==data['task_id'], 'replacement requires matching existing task')
        # Conductor is the sole writer; replacement is explicit and atomic.
        temp=None
        try:
            with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=directory,delete=False) as f:
                temp=Path(f.name); f.write(body)
            temp.replace(path)
        finally:
            if temp is not None and temp.exists(): temp.unlink()
    else:
        with path.open('x',encoding='utf-8') as f: f.write(body)
    return path


def read_records(directory):
    directory=clean_dir(directory)
    require(directory.is_dir(),'metrics directory is missing')
    result=[]
    for p in sorted(directory.glob('*.json')):
        d=load(p)
        require(p.stem==d['task_id'],'filename and task_id mismatch')
        result.append(d)
    return result


def usage_observations(path):
    """Observed counts from the optional Stop-hook sidecar (usage-v1). Only the three optional counts are taken."""
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 65536, 'usage file must be a small regular file')
    data=json_object(path.read_text(encoding='utf-8'))
    require(data.get('schema')=='usage-v1', 'unsupported usage file')
    out={}
    for key in ('input_tokens','output_tokens','child_agents'):
        require(key in data and exact_int(data[key]), f'usage {key} must be a nonnegative integer')
        out[key]=data[key]
    return out


def stats(values):
    known=[v for v in values if v is not None]
    return {'observed':len(known),'unknown':len(values)-len(known),
            'sum':sum(known) if known else None,'median':statistics.median(known) if known else None}


def summarize(records):
    def group(rows):
        metrics={k:stats([d[k] for d in rows]) for k in sorted(NUMBERS)}
        for k in sorted(OPTIONAL_COUNTS): metrics[k]=stats([d.get(k) for d in rows])
        metrics['agent_launches']=stats([len(d['agent_roles']) if d['agent_roles'] is not None else None for d in rows])
        metrics['lead_seconds']=stats([(timestamp(d['ended_at'])-timestamp(d['started_at'])).total_seconds() if d['started_at'] and d['ended_at'] else None for d in rows])
        currencies=sorted({d['cost']['currency'] for d in rows if d['cost'] is not None})
        costs={c:stats([d['cost']['amount'] for d in rows if d['cost'] is not None and d['cost']['currency']==c]) for c in currencies}
        review={p:stats([d['review_findings'][p] if d['review_findings'] is not None else None for d in rows]) for p in sorted({'P0','P1','P2','P3'})}
        tests={s:stats([d['test_results'][s] if d['test_results'] is not None else None for d in rows]) for s in sorted(STATUS)}
        return {'tasks':len(rows),'metrics':metrics,'review_findings':review,'test_results':tests,'cost_by_currency':costs,'cost_unknown':sum(d['cost'] is None for d in rows),'completion':{s:sum(d['completion']==s for d in rows) for s in sorted({'complete','incomplete','blocked','interrupted'})},'retrospective':{s:sum(d['retrospective']['status']==s for d in rows) for s in ('completed','none','not_run')}}
    cohorts={f'{c}/L{l}':group([d for d in records if d['cohort']==c and d['level']==l]) for c,l in sorted({(d['cohort'],d['level']) for d in records})}
    improvements={i:group([d for d in records if i in d['improvement_ids']]) for i in sorted({i for d in records for i in d['improvement_ids']})}
    phases={i:{f'{phase}/L{level}':group([d for d in records if d['improvement_phases'].get(i)==phase and d['level']==level])
               for phase,level in sorted({(d['improvement_phases'][i],d['level']) for d in records if i in d['improvement_phases']})}
            for i in improvements}
    return {'all':group(records),'by_cohort_and_level':cohorts,'by_improvement':improvements,'by_improvement_phase_and_level':phases,'limits':'Observed values only; different tasks/conditions do not establish causality.'}


def self_test():
    d=template('TEST-1'); validate(d)
    d['human_corrections']=0; d['unknown_reasons'].pop('human_corrections')
    d['started_at']='2026-01-01T00:00:00+00:00'; d['ended_at']='2026-01-01T00:00:10+00:00'
    for k in ('started_at','ended_at'): d['unknown_reasons'].pop(k)
    d['retrospective']['status']='none'; d['level']=1
    d['improvement_ids']=['IMP-001']; d['improvement_phases']={'IMP-001':'before'}
    for k,v in [('human_corrections',True),('task_id','../escape'),('level',4),('ended_at','2025-01-01T00:00:00+00:00')]:
        bad={**d,k:v}
        try: validate(bad)
        except (ValueError,TypeError): pass
        else: raise AssertionError('invalid record accepted')
    try: validate({**d,'unknown_reasons':{}})
    except ValueError: pass
    else: raise AssertionError('missing null reason accepted')
    with tempfile.TemporaryDirectory() as tmp:
        directory=Path(tmp).resolve()/'metrics'; path=record(directory,d)
        try: record(directory,d)
        except FileExistsError: pass
        else: raise AssertionError('overwrote record without consent')
        record(directory,d,replace=True)
        assert load(path)==d
        d2=template('TEST-2'); d2['level']=1; d2['improvement_ids']=['IMP-001']; d2['improvement_phases']={'IMP-001':'after'}; record(directory,d2)
        records=read_records(directory); report=summarize(records)
        assert report['all']['metrics']['human_corrections']=={'observed':1,'unknown':1,'sum':0,'median':0}
        assert report['all']['metrics']['lead_seconds']['sum']==10
        assert report['all']['retrospective']['not_run']==1
        assert 'normal/L1' in report['by_cohort_and_level']
        assert set(report['by_improvement_phase_and_level']['IMP-001'])=={'before/L1','after/L1'}
        (directory/'bad.json').write_text('{"schema":1,"schema":1}')
        try: read_records(directory)
        except ValueError: pass
        else: raise AssertionError('invalid JSON accepted')
    # Backward compatibility: a record written before the optional fields existed stays valid and summarizable.
    old=template('OLD-1'); [old.pop(k) for k in OPTIONAL_COUNTS]; [old['unknown_reasons'].pop(k) for k in OPTIONAL_COUNTS]
    validate(old); assert summarize([old])['all']['metrics']['input_tokens']['observed']==0
    new=quick_data('NEW-1','docs',0,'normal','complete','none',{'input_tokens':10,'output_tokens':0,'child_agents':0},{},[],[])
    assert new['input_tokens']==10 and new['output_tokens']==0 and new['child_agents']==0 and 'input_tokens' not in new['unknown_reasons']
    assert summarize([old,new])['all']['metrics']['child_agents']=={'observed':1,'unknown':1,'sum':0,'median':0}
    for bad in ({'input_tokens':-1},{'output_tokens':True},{'child_agents':1.5}):
        try: quick_data('NEW-2','docs',0,'normal','complete','none',bad,{},[],[])
        except (ValueError,TypeError): pass
        else: raise AssertionError('invalid optional count accepted')
    try: validate({**old,'bogus':1})
    except ValueError: pass
    else: raise AssertionError('unknown field accepted')
    q=quick_data('QUICK-1','docs',0,'normal','complete','none',{'agent_roles':[],'human_corrections':0},{'tokens':'not_available'},[],[])
    assert q['tokens'] is None and q['unknown_reasons']['tokens']=='not_available'
    assert q['human_corrections']==0 and q['agent_roles']==[] and q['retrospective']['status']=='none'
    q2=quick_data('QUICK-2','bug',1,'normal','complete','completed',{'agent_roles':['reviewer']},{},['LL-1'],['IMP-1'])
    assert q2['improvement_phases']=={'IMP-1':'candidate'}
    with tempfile.TemporaryDirectory() as tmp:
        path=record(Path(tmp).resolve()/'metrics',q)
        assert load(path)==q
        try: record(Path(tmp).resolve()/'metrics',q)
        except FileExistsError: pass
        else: raise AssertionError('quick allowed overwrite')
    for observations,reasons,lessons in [({'tokens':True},{},[]),({'bogus':0},{},[]),({'tokens':1},{'tokens':'not_observed'},[]),({}, {}, ['LL-1'])]:
        try: quick_data('QUICK-3','docs',0,'normal','complete','none',observations,reasons,lessons,[])
        except (ValueError,TypeError): pass
        else: raise AssertionError('invalid quick record accepted')
    with tempfile.TemporaryDirectory() as tmp:
        u=Path(tmp).resolve()/'u.json'
        u.write_text('{"schema":"usage-v1","input_tokens":7,"output_tokens":3,"child_agents":1,"cache_read_input_tokens":99}')
        assert usage_observations(u)=={'input_tokens':7,'output_tokens':3,'child_agents':1}
        for bad in ('{"schema":"x","input_tokens":1,"output_tokens":1,"child_agents":1}','{"schema":"usage-v1","input_tokens":true,"output_tokens":1,"child_agents":1}','{"schema":"usage-v1","input_tokens":1}'):
            u.write_text(bad)
            try: usage_observations(u)
            except (ValueError,TypeError): pass
            else: raise AssertionError('invalid usage file accepted')
    try: json_object('{"tokens":0,"tokens":1}')
    except ValueError: pass
    else: raise AssertionError('duplicate quick key accepted')
    print('PASS metrics: null vs zero, timestamps, validation, explicit replacement, aggregation, retrospective status, compact quick record')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test',action='store_true')
    sub=parser.add_subparsers(dest='command')
    p=sub.add_parser('template'); p.add_argument('task_id')
    p=sub.add_parser('record'); p.add_argument('--dir',type=Path,required=True); p.add_argument('--input',type=Path,required=True); p.add_argument('--replace',action='store_true')
    p=sub.add_parser('quick',help='Record one task and check its retrospective state without a temporary template')
    p.add_argument('task_id'); p.add_argument('--dir',type=Path,required=True)
    p.add_argument('--kind',choices=['feature','bug','refactor','docs','other'],required=True)
    p.add_argument('--level',type=int,choices=range(4),required=True)
    p.add_argument('--cohort',choices=['normal','baseline','harness'],default='normal')
    p.add_argument('--completion',choices=['complete','incomplete','blocked','interrupted'],required=True)
    p.add_argument('--retrospective',choices=['none','completed','not_run'],required=True)
    p.add_argument('--observations',default='{}',help='JSON of observed v1 fields only')
    p.add_argument('--usage-file',type=Path,help='usage-v1 sidecar written by the optional Stop hook; explicit --observations win')
    p.add_argument('--unknown-reasons',default='{}',help='JSON reason overrides for unobserved fields')
    p.add_argument('--lesson-id',action='append',default=[]); p.add_argument('--improvement-id',action='append',default=[])
    p=sub.add_parser('summary'); p.add_argument('--dir',type=Path,required=True)
    p=sub.add_parser('check'); p.add_argument('--dir',type=Path,required=True); p.add_argument('task_id')
    args=parser.parse_args()
    try:
        if args.self_test:
            require(args.command is None,'self-test takes no command'); self_test(); return 0
        if args.command=='template':
            require(identifier(args.task_id),'invalid task id'); output=template(args.task_id)
        elif args.command=='record':
            path=record(args.dir,load(args.input),args.replace); output={'recorded':path.name}
        elif args.command=='quick':
            observed=json_object(args.observations)
            if args.usage_file is not None: observed={**usage_observations(args.usage_file),**observed}
            data=quick_data(args.task_id,args.kind,args.level,args.cohort,args.completion,args.retrospective,
                            observed,json_object(args.unknown_reasons),args.lesson_id,args.improvement_id)
            path=record(args.dir,data)
            print(json.dumps({'recorded':path.name,'retrospective_record':args.retrospective,'limits':'Record presence/status only, not independent proof.'}))
            return 1 if args.retrospective=='not_run' else 0
        elif args.command=='summary': output=summarize(read_records(args.dir))
        elif args.command=='check':
            require(identifier(args.task_id),'invalid task id'); data=load(clean_dir(args.dir)/(args.task_id+'.json'))
            require(data['task_id']==args.task_id,'task id mismatch'); status=data['retrospective']['status']
            print(json.dumps({'retrospective_record':status,'limits':'Record presence/status only, not independent proof of execution.'}))
            return 1 if status=='not_run' else 0
        else: parser.error('command or --self-test is required')
        print(json.dumps(output,ensure_ascii=False,indent=2,allow_nan=False)); return 0
    except (ValueError,TypeError,OverflowError,OSError) as e:
        # Do not echo arbitrary record contents or user-provided paths.
        print(f'Metrics refused ({type(e).__name__}). Check record schema, path and permissions.',file=sys.stderr); return 1

if __name__=='__main__':
    sys.exit(main())

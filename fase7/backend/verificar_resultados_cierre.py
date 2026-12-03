"""Recalcula resultados del replay de Colab sin modelos ni descargas."""
import json, hashlib, math
from pathlib import Path
from collections import Counter
from statistics import median
from validar_cierre_fase7 import clip_metrics, metricas, negative_rate, persistence, episodes, visible
ROOT=Path(__file__).resolve().parents[1]/'evidencias_fase7'

def load(n): return json.loads((ROOT/n).read_text())
def verify(a,b):
    if isinstance(a,dict):
        for k,v in a.items(): verify(v,b[k])
    elif isinstance(a,(int,float)) and not isinstance(a,bool): assert math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10),(a,b)
    else: assert a==b,(a,b)
def main():
    report=load('cierre_colab_informe.json'); stages=report['etapas']
    audio=load('cierre_colab_predicciones_audio.json')
    falls=load('cierre_colab_predicciones_caidas.json')
    weapons=load('cierre_colab_predicciones_armas.json')
    assert len(audio)==105 and len({x['archivo'] for x in audio})==105
    for r in audio:
        flags=[x['score']>=.6 for x in r['ventanas']]
        assert flags==[x['alarma'] for x in r['ventanas']] and any(flags)==r['alarma_ventanas']
        verify(episodes([x['fin_s'] for x in r['ventanas']],flags,1.05),r['episodios'])
    verify(clip_metrics(audio,'alarma_ventanas'),stages['audio']['metricas'])
    verify(negative_rate(audio,'episodios'),stages['audio']['falsas_alarmas'])
    verify(stages['audio']['metricas'],load('audio_replay_local.json')['metricas'])
    act={r['archivo']:r['actividad'] for r in load('cauca_manifest.json')['videos']}
    ca=Counter(); aud=Counter()
    for r in audio:
        if r['alarma_ventanas']: aud[r['categoria']]+=1
    for name,rows in falls.items():
        assert len(rows)==(20 if name.startswith('cauca') else 64)
        assert len({x['archivo'] for x in rows})==len(rows)
        for r in rows:
            flags=[x['score'] is not None and x['score']>=.9 for x in r['ventanas']]
            assert flags==[x['alarma'] for x in r['ventanas']] and any(flags)==r['alarma_ventanas']
            assert (r['score_clip'] is not None and r['score_clip']>=.9)==r['alarma_clip']
            verify(episodes([x['fin_s'] for x in r['ventanas']],flags,2.1),r['episodios'])
            if name.startswith('cauca'):
                ca[(act[r['archivo']],'total')]+=1
                ca[(act[r['archivo']],'clip')]+=int(r['alarma_clip'])
                ca[(act[r['archivo']],'ventanas')]+=int(r['alarma_ventanas'])
        ref=stages['caidas']['corpus'][name]
        verify(clip_metrics(rows,'alarma_clip'),ref['clip'])
        verify(clip_metrics(rows,'alarma_ventanas'),ref['ventanas_alguna'])
        verify(negative_rate(rows,'episodios'),ref['falsas_alarmas'])
        assert ref['sin_cobertura_clip']==sum(r['score_clip'] is None for r in rows)
        assert ref['ventanas_sin_cobertura']==sum(x['score'] is None for r in rows for x in r['ventanas'])
    manifest={r['video']:r for r in load('uclm_continuo_manifest.json')['videos']}
    assert len(weapons)==26 and len({r['video'] for r in weapons})==26
    for r in weapons:
        m=manifest[r['video']]; assert m['clase']==r['clase']
        assert [visible(s['frame'],m['intervalos_visibles_0based']) for s in r['muestras']]==[s['visible'] for s in r['muestras']]
        flags=[s['score']>=.05 for s in r['muestras']]
        pers=persistence(flags,2)
        for flag,key in [(flags,'alarma'),(pers,'persistente')]:
            assert flag==[x[key] for x in r['muestras']]
            assert any(flag)==r['alarma_alguna' if key=='alarma' else 'alarma_persistente']
            assert any(f and s['visible'] for f,s in zip(flag,r['muestras']))==r['localizada' if key=='alarma' else 'localizada_persistente']
            verify(episodes([s['t'] for s in r['muestras']],flag,.21),r['episodios' if key=='alarma' else 'episodios_persistentes'])
        for i in r['intervalos']:
            hits=[x for x in r['muestras'] if i['inicio_frame']<=x['frame']<=i['fin_frame']]
            assert len(hits)==i['n_muestras']
            assert any(x[i['modo']] for x in hits)==i['detectado']
    eligible=[s for r in weapons for s in r['muestras'] if not r['clase'] or s['visible']]
    for key,local,clip,ep in [('alarma','localizada','alarma_alguna','episodios'),('persistente','localizada_persistente','alarma_persistente','episodios_persistentes')]:
        ref=stages['armas']['resultados'][key]
        verify(metricas([s['visible'] for s in eligible],[s[key] for s in eligible]),ref['muestras'])
        verify(metricas([r['clase'] for r in weapons],[r[local] if r['clase'] else r[clip] for r in weapons]),ref['grabacion_localizada'])
        verify(clip_metrics(weapons,clip),ref['grabacion_alguna'])
        verify(negative_rate(weapons,ep),ref['falsas_alarmas'])
        ir=[i for r in weapons for i in r['intervalos'] if i['modo']==key]
        delays=[i['retraso_s'] for i in ir if i['detectado']]
        verify(dict(total=len(ir),sin_muestras=sum(i['n_muestras']==0 for i in ir),detectados=len(delays),retraso_mediano_s=median(delays)),ref['intervalos'])
    result={'estado':'verificado','ejecucion_utc':'20261202_204841_363793','archivos':215,'muestras_armas_elegibles':len(eligible),
            'segundos_total_etapas':sum(x['segundos'] for x in stages.values()),
            'audio_alarmas_por_categoria':dict(aud),
            'cauca_alarmas_por_actividad':{a:{k:ca[a,k] for k in ['total','clip','ventanas']} for a in sorted({a for a,k in ca})},
            'sha256':{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted(ROOT.glob('cierre_colab_*.json')) if 'verificacion' not in x.name},
            'alcance':'Recalculo de predicciones exportadas; no nueva inferencia independiente.'}
    (ROOT/'cierre_colab_verificacion.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__': main()

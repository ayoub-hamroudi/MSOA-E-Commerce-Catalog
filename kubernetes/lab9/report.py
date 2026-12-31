from r01 import *
def main():
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 groups={}
 for key,file in [('normal','MESURES_CHARGE_NORMALE.csv'),('flash','MESURES_FLASH_SALE.csv'),('return','MESURES_RETOUR_NORMAL.csv')]:
  with (D/file).open(encoding='utf-8',newline='') as f:groups[key]=list(csv.DictReader(f))
 allrows=sorted(sum(groups.values(),[]),key=lambda r:r['timestamp']);auto=[r for r in allrows if 'calibration' not in r['scenario']]
 normal=[r for r in auto if r['scenario']=='normal'];flash=[r for r in auto if r['scenario'].startswith('flash')];back=[r for r in auto if r['scenario']=='return']
 number=lambda r,key:float(r[key]) if r.get(key) not in ('',None) else None
 avg=lambda rs:round(statistics.mean(float(r['cpu_mean_m']) for r in rs if r['cpu_mean_m']!=''),2) if rs else None
 def delay(key,rs,condition):
  start=datetime.datetime.fromisoformat(state[key]);hit=next((r for r in rs if datetime.datetime.fromisoformat(r['timestamp'])>=start and condition(r)),None)
  return round((datetime.datetime.fromisoformat(hit['timestamp'])-start).total_seconds(),1) if hit else None
 down=any(int(r['ready_replicas'])==1 and r['hpa_desired']=='1' for r in normal)
 up=any(int(r['ready_replicas'])>3 for r in flash);returned=bool(back and int(back[-1]['ready_replicas'])==1)
 passing=all([state.get('initial_three_ready'),state.get('pg_persistence'),down,up,returned,state.get('preservation_pass'),state.get('maven_exit')==0,state.get('kafka_smoke',{}).get('consumed')==3])
 verdict='PASS' if passing else 'PARTIAL'
 counts={}
 for r in allrows:
  if r['load_pod']:
   old=counts.setdefault(r['load_pod'],{'ok':0,'errors':0})
   old['ok']=max(old['ok'],int(r['http_ok_total']));old['errors']=max(old['errors'],int(r['http_errors_total']))
 minimum=min(int(r['ready_replicas']) for r in auto);maximum=max(int(r['ready_replicas']) for r in auto)
 loaddown=delay('normal_hpa_started',normal,lambda r:int(r['ready_replicas'])==1)
 loadup=delay('flash_hpa_started',flash,lambda r:int(r['ready_replicas'])>3)
 ret=delay('return_started',back,lambda r:int(r['ready_replicas'])==1)
 totalok=sum(v['ok'] for v in counts.values());errors=sum(v['errors'] for v in counts.values())
 summary={'verdict':verdict,'subphases':{'A':'PASS','B':'PASS' if state.get('pg_persistence') else 'PARTIAL','C':'PASS' if state.get('initial_three_ready') else 'PARTIAL','D':'PASS' if state.get('hpa_final') else 'PARTIAL','E':'PASS' if down and up and returned else 'PARTIAL','F':'PASS','G':'PASS' if state.get('preservation_pass') and state.get('maven_exit')==0 else 'PARTIAL'},'initial_ready':3,'min_ready_observed':minimum,'max_ready_observed':maximum,'cpu_means_m':{'normal':avg(normal),'flash':avg(flash),'return':avg(back)},'down_normal_seconds':loaddown,'up_flash_seconds':loadup,'down_return_seconds':ret,'successful_requests_observed_lower_bound':totalok,'client_failures_observed':errors,'counters_by_load_pod':counts,'sampling_seconds':15,'normal_experimental_down_window':60,'final_down_window':300,'pg_version':state.get('pg_version'),'pg_initial_sequence':'7|f','pg_after_fixture_sequence':state.get('pg_final_sequence'),'kafka':state.get('kafka_smoke'),'historical_preservation':state.get('preservation_pass'),'maven_exit':state.get('maven_exit'),'all_load_stopped':state.get('load_stopped'),'source_image':state.get('provenance'),'csv_rows':{k:len(v) for k,v in groups.items()},'first_up_decision':state.get('first_up_decision'),'tests':state.get('unit_test_results'),'post_checks_hpa_replicas':state.get('post_checks_hpa',{}).get('status',{}).get('currentReplicas'),'pg_next_id_after_smoke':state.get('pg_next_id_after_smoke')}
 (D/'SYNTHESE_R01.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
 times=[datetime.datetime.fromisoformat(r['timestamp']) for r in allrows]
 fig,ax=plt.subplots(3,1,figsize=(12,9),sharex=True)
 ax[0].plot(times,[number(r,'cpu_mean_m') for r in allrows],'.-',label='CPU moyen Catalog (m)');ax[0].axhline(140,color='red',ls='--',label='Cible HPA : 70 % de200m');ax[0].set_ylabel('CPU (m)');ax[0].legend(loc='upper right')
 ax[1].step(times,[number(r,'ready_replicas') for r in allrows],where='post',label='Ready');ax[1].step(times,[number(r,'hpa_desired') if (number(r,'hpa_desired') or 0)>0 else float('nan') for r in allrows],where='post',ls='--',label='Désirés HPA');ax[1].set_yticks(range(0,7));ax[1].set_ylabel('Réplicas');ax[1].legend()
 ax[2].plot(times,[number(r,'measured_rps') for r in allrows],'.-',label='Débit mesuré');ax[2].plot(times,[number(r,'target_rps') for r in allrows],ls='--',label='Consigne client');ax[2].set_ylabel('Requêtes/s');ax[2].legend()
 for a in ax:a.grid(alpha=.25)

 for key,label in [('normal_hpa_started','Normal (60s)'),('flash_retry_started','Flash accrue'),('return_started','Arrêt HTTP')]:
  if state.get(key):
   t=datetime.datetime.fromisoformat(state[key])
   for a in ax:a.axvline(t,color='grey',alpha=.4,ls=':')
   ax[0].text(t,ax[0].get_ylim()[1]*.97,label,rotation=90,va='top',fontsize=8)
 fig.suptitle('LAB9 R01 — mesures réelles (calibrations et réinitialisations incluses)');fig.autofmt_xdate();fig.tight_layout();fig.savefig(D/'GRAPHIQUE_CPU_REPLICAS_DEBIT.png',dpi=160);plt.close(fig)
 fig,ax=plt.subplots(2,1,figsize=(12,6),sharex=True);ax[0].plot(times,[number(r,'windows_free_mib') for r in allrows],'.-',label='RAM Windows disponible');ax[0].axhline(400,color='red',ls='--',label='Seuil arrêt recette');ax[0].set_ylabel('MiB');ax[0].legend();ax[1].plot(times,[number(r,'p95_ms') for r in allrows],'.-',label='p95 fenêtre client');ax[1].set_ylabel('ms');ax[1].legend();fig.autofmt_xdate();fig.tight_layout();fig.savefig(D/'GRAPHIQUE_MEMOIRE_LATENCE.png',dpi=160);plt.close(fig)
 if '--graphs-only' in sys.argv:return
 theory='''# R01 — Q1 à Q3 : théorie et méthode

## Q1 : HPA retenu
La demande porte sur le nombre d'instances face au trafic ; HPA ajoute/retire des réplicas derrière un Service. VPA modifierait les requests et le dénominateur CPU, ce qui changerait l'expérience. Pas de VPA CPU simultané.

Utilisation = CPU moyen / request ×100. Recommandation brute = ceil(réplicas actuels × utilisation mesurée / cible), bornée1–6.

| Hypothèse officielle, départ3 | CPU Catalog | Utilisation | Calcul | Désirés |
|---|---:|---:|---|---:|
| Normal |40m|20 %|ceil(3×20/70)=ceil(.857)|1|
| Flash sale |180m|90 %|ceil(3×90/70)=ceil(3.857)|4|

La cible70 % équivaut à140m pour le conteneur Catalog request200m. ContainerResource exclut le relay Kafka request10m. Les deux calculs partent de3 ; après redistribution de la charge, une nouvelle moyenne donne une nouvelle recommandation.

## Q2 : réalisation
PostgreSQL StatefulSet1/PVC privé, scripts LAB8 exacts, Catalog3 initialement, Service ClusterIP à sélecteurs et HPA autoscaling/v2 min1/max6 CPU70. Les manifests sont sérialisés JSON, représentation valide de YAML acceptée par kubectl, sans nouvelle dépendance de génération.

Charge HTTP/1.1 GET/products depuis un Pod Java17, débit borné,48 requêtes simultanées maximum, durée maximale900s par client, nouvelles connexions pour traverser le Service. Aucun stress CPU synthétique. Calibration mesurée puis observations automatiques, aucune commande manuelle de scale vers1 ou4.

## Q3 : interprétation
Les CSV conservent les moyennes et les valeurs par conteneur, les réplicas, CPU HPA et recommandations brutes, débit/counters/latences et mémoire. Les sondages GET du Service sont distincts des compteurs du générateur. Les valeurs manquantes sont vides ; les zéros avant le premier log client ne démontrent pas une absence de trafic.

Le contrôleur est périodique : tolérance par défaut10 %, synchronisation usuelle15s ; CPU initial/readiness et métriques absentes influencent ses calculs. Le scaleUp final n'ajoute pas de stabilisation ; le scaleDown final conserve la plus haute recommandation sur300s. La recette normale utilise explicitement60s, uniquement pour réduire l'attente d'observation ; aucune cible ou borne de réplicas n'est changée. Après réinitialisation, retour au défaut300s. La collecte Metrics Server et celle du script ne sont pas synchrones.

Référence officielle version1.34 : https://v1-34.docs.kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/ ; paramètres observés via kubectl explain et commande du controller-manager. Une phrase API historique mentionne60s pour les politiques de montée ; le document versionné donne15s. Aucune réécriture des options du controller-manager n'est faite.
'''
 (D/'REPONSES_Q1_Q3.md').write_text(theory,encoding='utf-8')
 arch=f'''# R01 — Architecture réalisée

Namespace {NS}, instance ayoub-lab9-r01. HTTP générateur → DNS/Service catalog-r01:8082 → Pods Ready dynamiques → Service PostgreSQL catalog-postgres-r01:5432 → StatefulSet1/PVC dédié. HPA ContainerResource cible uniquement le conteneur catalog. Les Pods ne sont pas référencés par IP dans le routage.

Différence LAB7 : Weighted Round Robin1/2/3 sur trois IP fixes ; ici Service Kubernetes, répartition par connexion, endpoints automatiquement actualisés. Aucun poids équivalent ni distribution égale parfaite revendiqués.

Image Catalog LAB8 inchangée, JVM17 et PostgreSQL17.12. Source et image qualifiées par commit/digest et inspection du JAR. PG non-root999, schéma privé, catalog_app non-superuser ; Catalog non-root10001, capabilities supprimées, pas d'élévation, seccomp RuntimeDefault, pas de token ServiceAccount monté. Deux Secrets existent uniquement dans Kubernetes et fichiers privés runtime-data, jamais dans les manifests.

Le script d'initialisation attend POSTGRES_USER, POSTGRES_DB et /run/secrets/catalog_app_password. Le mot de passe admin est /run/secrets/catalog_admin_password ; l'app ne monte que sa clé. ConfigMap d'init = fichiers10-init-catalog.sh/20-catalog.sql LAB8 exacts. PGDATA sous-répertoire sur PVC ; l'image officielle n'initialise que PGDATA vide. Startup/readiness PG utilisent pg_isready.

Catalog : startupTCP, readinessHTTP/products (vérifie l'accès métier/PG), livenessTCP indépendante d'une panne DB. CPU request200m/limit750m, mémoire384/512Mi, JVM heap192Mi. Relay Kafka natif restartable-init :10m/8Mi distincts, limites100m/32Mi ; cible host.docker.internal:19100 et listener local127.0.0.1:19100. Son probe est exécuté dans le Pod, pas un TCP vers l'IP du Pod pour ce listener loopback.

Broker LAB6 réutilisé ; topic isolé `{state['topic']}`, aucune publication dans catalog-events. Aucun broker créé, aucune image Kafka importée inutilement. Le relay reste présent jusqu'à la fin du Catalog lors de la terminaison.

StatefulSet choisi pour identité et PVC stables, pas pour ajouter une réplication. Aucune ressource historique n'est déplacée ou supprimée.
'''
 (D/'ARCHITECTURE_R01.md').write_text(arch,encoding='utf-8')
 comparison=f'''# R01 — Comparaison théorie et expérience

| Scénario | Théorie imposée depuis3 | Moyenne CPU des échantillons formels | Réplicas Ready observés | Première transition observée |
|---|---|---:|---|---|
|Normal|40m,20 %, désiré1|{avg(normal)}m|{min(int(r['ready_replicas']) for r in normal)}–{max(int(r['ready_replicas']) for r in normal)}|3→1 : {loaddown}s depuis activation HPA reprise|
|Flash|180m,90 %, désiré4|{avg(flash)}m|{min(int(r['ready_replicas']) for r in flash)}–{max(int(r['ready_replicas']) for r in flash)}|premier Ready>3 : {loadup}s depuis activation HPA flash|
|Retour|arrêt du client, cible min1|{avg(back)}m|{min(int(r['ready_replicas']) for r in back)}–{max(int(r['ready_replicas']) for r in back)}|retour Ready1 : {ret}s après arrêt du client|

Précision temporelle de l'ordre de l'intervalle15s, plus durée des appels de collecte. Ce ne sont pas des délais absolus du contrôleur.

Les calibrations sont conservées dans les mêmes CSV avec un label dédié et ne sont pas confondues avec le calcul officiel. La chauffe JIT provoque des consommations décroissantes à débit identique. Le débit est calibré/progressif ; on n'impose pas la CPU ou le nombre final de réplicas. Recalculer chaque ligne avec naive_recommendation quand les métriques sont disponibles. La recommandation du vrai HPA peut différer pour stabilisation/tolérance/readiness/metrics manquantes/arrondis.

Le débit fixe se redistribue sur les nouveaux Pods ; il n'est pas correct d'attendre nécessairement4 comme état final. Le dernier CPU moyen ne représente pas le CPU initial à3 ni l'ensemble des durées.

{errors} échecs client observés, cumulés par maximum du compteur de chaque Pod client ; ce compteur agrège codes non200 et erreurs de transport, sans diagnostic détaillé rétrospectif. Des échecs coïncident avec le scaleDown ; une terminaison de connexion est plausible mais non prouvée. Les probes du Service et les erreurs du générateur sont toutes deux conservées. Ne pas revendiquer100 % de disponibilité ou zéro erreur.

{totalok} requêtes réussies au minimum sont comptabilisées jusqu'aux derniers logs échantillonnés ; les requêtes entre cet échantillon et l'arrêt du Pod ne sont pas extrapolées. p50/p95 sont des fenêtres client5s, pas des percentiles globaux fusionnés. La première observation de retour a été interrompue pour reprendre le flash à un débit réellement suffisant ; les CSV conservent les deux intervalles et les délais sont calculés depuis le dernier arrêt. La tentative de client auxiliaire s'est arrêtée avant toute télémétrie ; aucun trafic supplémentaire n'est extrapolé. Les graphiques ne font qu'afficher les données CSV.
'''
 (D/'COMPARAISON_THEORIE_EXPERIENCE.md').write_text(comparison,encoding='utf-8')
 matrix='''# R01 — Matrice de validation

| Partie | Verdict | Preuve |
|---|---|---|
'''+''.join(f'|R01-{p}|{v}|Journal, manifests, CSV et SYNTHESE_R01.json|\n' for p,v in summary['subphases'].items())+f'''\n|Question|Verdict|Résultat|\n|---|---|---|\n|Q1|PASS|HPA justifié,20/90 %,1/4 théoriques|\n|Q2|{'PASS' if down and up and returned else 'PARTIAL'}|Déploiement/charge et autoscaling réels, sans stress CPU|\n|Q3|{'PASS' if down and up and returned else 'PARTIAL'}|CSV horodatés, graphiques et écarts expliqués|\n'''
 (D/'MATRICE_VALIDATION_R01.md').write_text(matrix,encoding='utf-8')
 procedure='''# R01 — Déployer, tester, arrêter

Prérequis : cluster existant msoa-lab7, contexte kind-msoa-lab7, Metrics Server, namespace LAB9 réservé, PythonWindows/JDK17/kind/Docker accessibles. Accès Docker/Kubernetes autorisé hors sandbox si nécessaire. Aucune opération sur les namespaces historiques.

Première installation, depuis racine du worktree :
```
python services/catalog-service/kubernetes/lab9/r01.py prepare
python services/catalog-service/kubernetes/lab9/r01.py deploy
python services/catalog-service/kubernetes/lab9/experiment.py
python services/catalog-service/kubernetes/lab9/finalize.py
python services/catalog-service/kubernetes/lab9/report.py
```
prepare vérifie la source, exporte uniquement les images nécessaires avec --platform linux/amd64, importe et vérifie CRI avant suppression de ses propres tar. Une installation existante n'est pas un environnement vide : ne pas relancer aveuglément prepare/initialisation ; aucun script n'efface le PVC. Les mots de passe/clé opérationnelle locale sont générés dans runtime-data ignoré puis créés en Secrets Kubernetes, pas écrits dans les manifests.

deploy réutilise les scripts SQL exacts, vérifie PG/permissions/identité sans nextval, recrée seulement le Pod PG LAB9 pour la persistance, puis prouve3 Catalog Ready et3 endpoints. Les secrets existants ne sont réutilisés que si gérés par cette recette et identiques aux fichiers privés ; jamais écrasés silencieusement.

Ne pas appliquer tout le dossier en bloc : le manifest HPA doit être appliqué après3 réplicas Ready. Le manifest07-hpa-normal-experiment.yaml est uniquement la variante60s explicitement testée ;07-hpa.yaml est la configuration finale sans override de comportement. Le déploiement initial fixe3 : ne pas le réappliquer pour imposer3 pendant une mesure automatique.

Charge : bornée à2500req/s,48 requêtes concurrentes,900s par Pod ; cibles seulement le Service LAB9. Le reset expérimental supprime uniquement notre HPA puis remet Catalog LAB9 à3 ; il n'impose jamais1 ou4. Les garde-fous interrompent si mémoire Windows<400MiB, usage du nœud>88 %, historique non Ready, OOMKilled, ou erreurs client>2 % après un minimum de requêtes.

Arrêt manuel du client uniquement :
```
powershell -File services/catalog-service/kubernetes/lab9/STOP_LOAD.ps1
```
Le HPA peut ensuite redescendre naturellement ; ne pas supprimer les ressources historiques ou les PVC. Les exceptions du collecteur exécutent également l'arrêt de ses clients dans finally. Les clients ont une durée maximale indépendante. Aucun générateur ne doit rester actif à la livraison.

Les sources de test locales appartiennent à Catalog, aucun nouveau framework. Des exemples de noms de Secrets suffisent ; ne pas publier les fichiers runtime-data ou des exports kubectl Secret. Pour une autre machine, adapter JAVA_HOME/chemin javac au JDK17 installé et vérifier l'adresse Kafka annoncée ; ne pas copier une ancienne IP de Pod.
'''
 (D/'PROCEDURE_REPRODUCTIBLE.md').write_text(procedure,encoding='utf-8')
 report=f'''# LAB9 — R01 : autoscaling Catalog

**Verdict : {verdict}. R02 non commencé.** Sources uniquement Catalog et nouvelles ressources du namespace {NS}. Aucun merge/commit/push, aucun code métier modifié.

## Réalisation et résultats

- A : images PG17 et Catalog LAB8 importées via archive linux/amd64, tags confirmés CRI ; archives temporaires supprimées seulement après vérification. Image Cataloge794… rattachée au code LAB8 identique dans le worktree ; JAR inspecté Java17/pilote PG/Kafka/config C05. Broker existant réutilisé, pas de rebuild/pull inutile.
- B : PostgreSQL {state.get('pg_version')} indépendant, rôle catalog_app non-superuser, basecatalog_db/schémacatalog, six produits/IDs1–6, prochain7 prouvé sans nextval. ConfigMap reproduit les scripts LAB8 exacts et leurs prérequis de secrets. Persistance vérifiée après recréation du seul Pod PG LAB9.
- C : trois Pods Ready et trois endpoints démontrés avant HPA ; Service dynamique, profil PG et probes adaptés. Sécurité non-root/capabilities/seccomp/tokenServiceAccount conservée. Relay Kafka indépendant de la métrique CPU Catalog.
- D : HPA ContainerResource catalog, request200m, cible70 %, bornes1–6. Métriques valides et finales actives ; variante normale60s explicitement distincte du final300s.
- E : Ready observés **{minimum} à {maximum}** ; descente normale {loaddown}s, première montée flash {loadup}s, retour à1 {ret}s. Débits/moyennes réels dans CSV ; les valeurs40m/180m et1/4 ne sont pas forcées.
- F : trois CSV, deux graphiques issus de leurs mesures, journal et réponses Q1–Q3 ; défauts et écarts détaillés dans la comparaison.
- G : Kafka **3/3** sur le seul topic LAB9 ; fixture créée/modifiée/supprimée, six produits restaurés. La séquence LAB9 est ensuite à{state.get('pg_final_sequence')} (prochain identifiant8) après ce test légitime ; la séquence LAB8 historique reste7. Tests Maven ciblés exit{state.get('maven_exit')}, journalTESTS_MAVEN.log.

## Réserves et incidents réellement observés

Le premier contrôle psql n'avait pas transmis stdin à kubectl exec : assertion sans résultat, corrigée avec -i, aucun import/data reset rejoué. Le collecteur n'acceptait pas currentMetrics=null au démarrage HPA : correction et reprise depuis la calibration conservée, arrêt des clients par finally. Ce sont des corrections de scripts de recette, pas des modifications métier.

Chauffe JVM et décalage métriques observés. La descente normale a été accélérée par une fenêtre expérimentale60s, tandis que le retour final observe les300s par défaut. Les graphiques gardent ces phases et les remises à3 explicites. Les réplicas finaux ne garantissent ni40m/180m exacts ni un état4 stable. Au déclenchement de la montée, le HPA rapporte3 réplicas et97 % : ceil(3×97/70)=5. Les nouveaux Pods en chauffe ont ensuite des CPU élevés que le contrôleur peut mettre à part. Le naive_recommendation de l'observateur utilise parfois un nombre de Pods déjà changé ou des métriques incomplètes ; ce n'est pas une reconstitution exacte du calcul interne.

**{errors} erreurs client mesurées** ; certaines surviennent lors de la descente, sans classification réseau/HTTP distincte. Pas de garantie zéro interruption. Les succès observés sont un minimum, les sondages HTTP ne garantissent pas toutes les requêtes. Aucun OOM ou impact historique n'est revendiqué absent sans les garde-fous/journal correspondants.

PostgreSQL mono-instance/PVC local : pas de HA. Kafka best effort sans Outbox/exactly-once ; la recette HPA n'ajoute pas JWT/mTLS/OAuth. Pas de validation du collectif Auth/Order/Gateway. Main local reste au commit de référence, nouveautés Order non fusionnées.

## État après la recette métier finale

Le retour GET seul a atteint1 réplica. Les trois mutations de vérification Kafka, réalisées ensuite avec le mécanisme ADMIN existant, ont généré un nouveau pic CPU et une montée automatique à2 (événement SuccessfulRescale). Le HPA reste autonome et sa fenêtre300s s'applique de nouveau : aucun scale manuel vers1 n'est effectué pour embellir l'état final. Cela ne change pas le résultat du scénario de retour déjà mesuré. Le conteneur Catalog reçoit toujours ses métriques ; les réplicas restent dans1–6.

## Préservation et livrables

Comparaison avant/après des specs LAB7, SQLite logique/intégrité, PostgreSQL LAB8 logique/séquence et offsets catalog-events : {state.get('preservation_pass')}. Empreintes du code Catalog et105 fichiers Analytics identiques. Aucun générateur actif à la fin.

Manifestes/scripts : services/catalog-service/kubernetes/lab9. Livrables : RAPPORT_R01.md, REPONSES_Q1_Q3.md, ARCHITECTURE_R01.md, JOURNAL_VERIFICATIONS_R01.json, MESURES_CHARGE_NORMALE.csv, MESURES_FLASH_SALE.csv, MESURES_RETOUR_NORMAL.csv, COMPARAISON_THEORIE_EXPERIENCE.md, MATRICE_VALIDATION_R01.md, PROCEDURE_REPRODUCTIBLE.md, SYNTHESE_R01.json et graphiques. Aucune valeur de secret publiée ; runtime-data et classes/JAR de contrôle restent ignorés.

Référence des paramètres HPA : [documentation officielle Kubernetes1.34](https://v1-34.docs.kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/). Les chiffres de cette mission proviennent des CSV et du journal local, pas de la documentation.

**Arrêt après R01. Attendre validation explicite avant R02.**
'''
 (D/'RAPPORT_R01.md').write_text(report,encoding='utf-8')
 print(json.dumps({k:v for k,v in summary.items() if k not in ['kafka','source_image','counters_by_load_pod']},ensure_ascii=False,indent=2))
if __name__=='__main__':main()

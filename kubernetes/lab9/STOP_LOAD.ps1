kubectl --context kind-msoa-lab7 -n lab9-catalog-ayoub delete pod -l 'app.kubernetes.io/name=load,app.kubernetes.io/instance=ayoub-lab9-r01' --grace-period=15 --wait=true

# Laptop Price Prediction

Практична робота №3. Прогнозування вартості ноутбуків за допомогою Kubeflow Pipelines та Decision Tree Regressor.

## Підготовка

Потрібні Docker, Git, Python 3.10, Kind, k3d, kubectl, Git Bash, ArgoCD CLI та jq.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python pipeline.py
```

## Kubeflow (Kind)

```powershell
kind create cluster --name kubeflow --config kind-config.yaml
git clone --depth 1 --branch v1.10.0 https://github.com/kubeflow/manifests.git manifests
kubectl --context kind-kubeflow apply --server-side --force-conflicts -k .\kubeflow-config
kubectl --context kind-kubeflow get pods -A
kubectl --context kind-kubeflow port-forward -n istio-system svc/istio-ingressgateway 8080:80
```

За потреби повторити apply після готовності компонентів. Відкрити http://localhost:8080.

## ArgoCD + deployKF (k3d)

```powershell
k3d cluster create deploykf --image rancher/k3s:v1.28.8-k3s1
git -c core.longpaths=true clone --depth 1 --branch v0.1.5 https://github.com/deployKF/deployKF.git deploykf
kubectl --context k3d-deploykf create namespace argocd
kubectl --context k3d-deploykf apply -n argocd -k .\argocd-config
kubectl --context k3d-deploykf apply -f .\deploykf-app-of-apps.yaml
```

Після запуску ArgoCD виконати в Git Bash (kubectl 1.28.8, ArgoCD CLI 2.10.11 та jq мають бути в PATH):

```bash
kubectl config use-context k3d-deploykf
export MSYS2_ARG_CONV_EXCL='*'
export ARGOCD_PRUNE_MODE=prompt
export ARGOCD_SYNC_TIMEOUT_SECONDS=1200
export ARGOCD_WAIT_TIMEOUT_SECONDS=1200
bash ./deploykf/scripts/sync_argocd_apps.sh
```

Додати `127.0.0.1 deploykf.example.com` у файл hosts.

```powershell
kubectl --context k3d-deploykf port-forward -n deploykf-istio-gateway svc/deploykf-gateway 8080:http 8443:https
```

Відкрити https://deploykf.example.com:8443/ та вибрати namespace `team-1`.

## Запуск і результати

В обох кластерах завантажити `pipeline.yaml`, створити експеримент та запустити pipeline: `load-data`, `train-model`, `predict-price`.

- Датасет: 2160 записів.
- MAE: 357.78 EUR.
- Прогноз: 1281.72 EUR (Intel Core i7, 16 GB RAM, 512 GB Storage, RTX 3050).

Зміну конфігурації Dashboard виконано через `deploykf-app-of-apps.yaml` та синхронізацію ArgoCD (OutOfSync -> Synced).

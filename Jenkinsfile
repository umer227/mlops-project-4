// CI/CD for the Real-Time Fraud Detection System
//
//   GitHub -> Unit tests -> Validate (Terraform + K8s) -> Train & register (MLflow)
//          -> Export champion model -> Docker build -> Test image -> Deploy (Deployment/ReplicaSet, 3 pods)
//          -> Smoke test through the Kubernetes Service
//
// Jenkins runs in Docker (container p4-jenkins) on the cluster's Docker network "p4-fraud":
//   - MLflow server        : http://p4-mlflow:5000
//   - Kubernetes API        : kubeconfig mounted at /var/jenkins_home/.kube/config (read-only)
//   - Docker daemon of node : tcp://192.168.60.2:2376 (TLS certs mounted read-only), so the image
//                             is built directly where the pods run (no registry needed)

pipeline {
    agent any
    options {
        timeout(time: 60, unit: 'MINUTES')
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '15'))
    }
    triggers {
        pollSCM('H/15 * * * *')        // GitHub cannot call a webhook on 127.0.0.1, so Jenkins polls
    }
    parameters {
        booleanParam(name: 'RETRAIN', defaultValue: true, description: 'Train a new model and register it in MLflow')
        string(name: 'N_ESTIMATORS', defaultValue: '120', description: 'Random Forest: number of trees')
        string(name: 'MAX_DEPTH', defaultValue: '14', description: 'Random Forest: max depth')
    }
    environment {
        PY                  = '/opt/venv/bin/python'
        MLFLOW_TRACKING_URI = 'http://p4-mlflow:5000'
        MLFLOW_DISABLE_TELEMETRY = 'true'
        KUBECONFIG          = '/var/jenkins_home/.kube/config'
        DOCKER_HOST         = 'tcp://192.168.60.2:2376'
        DOCKER_TLS_VERIFY   = '1'
        DOCKER_CERT_PATH    = '/var/jenkins_home/.docker-p4'
        IMAGE               = "fraud-api:1.0.${BUILD_NUMBER}"
        API_URL             = 'http://192.168.60.2:30080'
        TF_IN_AUTOMATION    = '1'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'git log -1 --format="commit %h  %an  %s"'
            }
        }

        stage('Unit tests') {
            steps {
                sh '$PY -m pytest --junitxml=reports/junit.xml'
            }
            post {
                always { junit 'reports/junit.xml' }
            }
        }

        stage('Validate IaC & manifests') {
            steps {
                sh '''
                    terraform -chdir=infra fmt -check -recursive
                    terraform -chdir=infra init -backend=false -input=false -no-color > /dev/null
                    terraform -chdir=infra validate -no-color
                    kubectl apply -k k8s/fraud-api --dry-run=server
                    kubectl kustomize k8s/monitoring > /dev/null && echo "k8s/monitoring renders"
                '''
            }
        }

        stage('Train & register (MLflow)') {
            // params are null in the very first build (Jenkins learns them from this file) -> defaults
            when { expression { params.RETRAIN != false } }
            steps {
                sh """
                    \$PY src/train.py --data /data/creditcard.csv --n-jobs 2 \
                        --n-estimators ${params.N_ESTIMATORS ?: '120'} --max-depth ${params.MAX_DEPTH ?: '14'} \
                        --run-name jenkins-build-${env.BUILD_NUMBER} --source jenkins
                """
            }
        }

        stage('Export champion model') {
            steps {
                sh '$PY src/export_model.py --alias champion --out model'
                archiveArtifacts artifacts: 'model/metadata.json', fingerprint: true
            }
        }

        stage('Build Docker image') {
            steps {
                sh '''
                    docker build -t ${IMAGE} -t fraud-api:latest .
                    docker image ls fraud-api
                '''
            }
        }

        stage('Test image') {
            steps {
                sh '''
                    docker rm -f p4-ci-test >/dev/null 2>&1 || true
                    docker run -d --name p4-ci-test ${IMAGE}
                    trap 'docker rm -f p4-ci-test >/dev/null' EXIT
                    for i in $(seq 1 30); do
                        if docker exec p4-ci-test python -c "import urllib.request as u; print(u.urlopen('http://127.0.0.1:8000/health').read().decode())" 2>/dev/null; then
                            echo "container healthy after $i attempt(s)"; exit 0
                        fi
                        sleep 2
                    done
                    docker logs p4-ci-test; exit 1
                '''
            }
        }

        stage('Deploy to Kubernetes') {
            steps {
                sh '''
                    kubectl apply -k k8s/fraud-api
                    kubectl -n fraud-detection set image deployment/fraud-api api=${IMAGE}
                    kubectl -n fraud-detection annotate deployment/fraud-api --overwrite \
                        kubernetes.io/change-cause="Jenkins build ${BUILD_NUMBER}: ${IMAGE}"
                    kubectl -n fraud-detection rollout status deployment/fraud-api --timeout=300s
                    kubectl -n fraud-detection get deployment,replicaset,pods -o wide
                '''
            }
        }

        stage('Smoke test') {
            steps {
                sh '''
                    VERSION=$($PY -c "import json; print(json.load(open('model/metadata.json'))['model_version'])")
                    $PY scripts/smoke_test.py ${API_URL} --expect-version ${VERSION}
                '''
            }
        }
    }

    post {
        failure {
            echo 'Pipeline failed: the previous ReplicaSet keeps serving (rolling update with maxUnavailable=0).'
        }
        success {
            echo "Deployed ${env.IMAGE} with 3 replicas: model from MLflow registry alias 'champion'."
        }
    }
}

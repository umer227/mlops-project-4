# Jenkins LTS + the tools the Jenkinsfile needs: Python (tests, training, MLflow client),
# Docker CLI (builds the API image in the cluster's Docker daemon), kubectl and Terraform.
FROM docker:29-cli AS dockercli

FROM jenkins/jenkins:lts
USER root
ARG KUBECTL_VERSION=v1.34.0
ARG TERRAFORM_VERSION=1.17.3
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-venv curl unzip ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && curl -fsSLo /usr/local/bin/kubectl "https://dl.k8s.io/release/${KUBECTL_VERSION}/bin/linux/amd64/kubectl" \
 && chmod +x /usr/local/bin/kubectl \
 && curl -fsSLo /tmp/tf.zip "https://releases.hashicorp.com/terraform/${TERRAFORM_VERSION}/terraform_${TERRAFORM_VERSION}_linux_amd64.zip" \
 && unzip -q /tmp/tf.zip terraform -d /usr/local/bin && rm /tmp/tf.zip
COPY --from=dockercli /usr/local/bin/docker /usr/local/bin/docker
COPY requirements*.txt /tmp/req/
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r /tmp/req/requirements-dev.txt

USER jenkins
# no setup wizard; the pipeline job (Jenkinsfile from GitHub) is created at start-up
ENV JAVA_OPTS="-Xmx384m -Djenkins.install.runSetupWizard=false"
COPY jenkins/plugins.txt /usr/share/jenkins/ref/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/ref/plugins.txt
COPY jenkins/init.groovy.d/ /usr/share/jenkins/ref/init.groovy.d/

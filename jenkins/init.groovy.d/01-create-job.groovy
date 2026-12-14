// Runs at every Jenkins start: creates the CI/CD job "Pipeline script from SCM" (GitHub repo -> Jenkinsfile).
import hudson.plugins.git.BranchSpec
import hudson.plugins.git.GitSCM
import hudson.plugins.git.UserRemoteConfig
import jenkins.model.Jenkins
import jenkins.model.JenkinsLocationConfiguration
import org.jenkinsci.plugins.workflow.cps.CpsScmFlowDefinition
import org.jenkinsci.plugins.workflow.job.WorkflowJob

def j = Jenkins.get()
j.setNumExecutors(1)
def loc = JenkinsLocationConfiguration.get()
loc.setUrl('http://127.0.0.1:8091/')
loc.save()

def repo = System.getenv('P4_GIT_REPO') ?: 'https://github.com/umer227/mlops-project-4.git'
def scm = new GitSCM([new UserRemoteConfig(repo, null, null, null)], [new BranchSpec('*/main')],
                     null, null, [])
def name = 'fraud-detection-cicd'
def job = j.getItem(name) ?: j.createProject(WorkflowJob, name)
job.setDescription('Fraud detection MLOps CI/CD: GitHub -> unit tests -> validate IaC -> train + register (MLflow) -> Docker build -> deploy to Kubernetes (3 replicas) -> smoke test')
def flow = new CpsScmFlowDefinition(scm, 'Jenkinsfile')
flow.setLightweight(true)
job.setDefinition(flow)
job.save()
j.save()
println "Job '${name}' created/updated (SCM: ${repo})"

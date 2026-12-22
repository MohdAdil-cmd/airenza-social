"""Keeps trying to create the Always Free Oracle server (stack 'airenza-n8n-free-server')
until Oracle has free capacity in Mumbai. When it works: Telegram message with the n8n link,
then this retry workflow switches itself off. Only runs the saved Always Free plan; never upgrades."""
import os, sys, time
import oci
import requests

STACK_NAME = "airenza-n8n-free-server"
cfg = oci.config.from_file()
TENANCY = cfg["tenancy"]
rm = oci.resource_manager.ResourceManagerClient(cfg)
compute = oci.core.ComputeClient(cfg)
vnet = oci.core.VirtualNetworkClient(cfg)


def tg(text):
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if tok and chat:
        requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", data={"chat_id": chat, "text": text}, timeout=60)


def disable_self():
    repo, token = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_TOKEN")
    if repo and token:
        r = requests.put(f"https://api.github.com/repos/{repo}/actions/workflows/oracle-retry.yml/disable",
                         headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}, timeout=60)
        print("disable workflow:", r.status_code)


def running_instance():
    for i in compute.list_instances(TENANCY).data:
        if i.lifecycle_state in ("RUNNING", "PROVISIONING", "STARTING"):
            return i
    return None


def public_ip(inst):
    for _ in range(20):
        for att in compute.list_vnic_attachments(TENANCY, instance_id=inst.id).data:
            if att.lifecycle_state == "ATTACHED":
                ip = vnet.get_vnic(att.vnic_id).data.public_ip
                if ip:
                    return ip
        time.sleep(15)
    return None


def success(inst):
    ip = public_ip(inst)
    url = f"https://n8n-{ip.replace('.', '-')}.sslip.io" if ip else "(check Oracle console for the public IP)"
    tg("✅ Your free Oracle server is created!\n\n"
       f"n8n will be ready in about 10 minutes at:\n{url}\n\n"
       "Open it and create your n8n owner account right away (set a strong password).")
    print("SUCCESS", url)
    disable_self()


inst = running_instance()
if inst:
    success(inst)
    sys.exit(0)

stacks = rm.list_stacks(compartment_id=TENANCY, display_name=STACK_NAME).data
if not stacks:
    sys.exit("Stack not found: " + STACK_NAME)
stack_id = stacks[0].id

job = rm.create_job(oci.resource_manager.models.CreateJobDetails(
    stack_id=stack_id,
    display_name="auto-retry-apply",
    job_operation_details=oci.resource_manager.models.CreateApplyJobOperationDetails(
        execution_plan_strategy="AUTO_APPROVED"))).data
print("apply job:", job.id)

state = job.lifecycle_state
for _ in range(60):  # up to ~15 minutes
    state = rm.get_job(job.id).data.lifecycle_state
    if state in ("SUCCEEDED", "FAILED", "CANCELED"):
        break
    time.sleep(15)
print("job state:", state)

inst = running_instance()
if state == "SUCCEEDED" or inst:
    success(inst or running_instance())
else:
    print("No free capacity yet. Will try again in 30 minutes.")

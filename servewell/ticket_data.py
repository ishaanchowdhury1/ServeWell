"""
Synthetic ticket generator for the L1/L2 router.

There are no real tickets in this project, so the router is trained and tested on
tickets that are generated here from hand-written phrasings. To keep the test fair:

  - Every issue has 6 phrasings. Phrasings 0-3 are used to build TRAINING tickets
    and phrasings 4-5 are used only for TEST tickets, so the test set contains
    wordings the model has never seen.
  - About 15% of tickets get a distractor sentence that mentions the other level
    (for example an L1 ticket that mentions the database team).
  - Labels follow a written policy (see `policy_label`) and then 8% of labels are
    flipped at random, to imitate two people disagreeing about the same ticket.
    So even a perfect model cannot score 100%.

The data is still made up by the project author, so any score measured on it says
how well the model learns this policy from this kind of text. It does not say how
the router would do on real tickets.
"""

import math
import random
from typing import Any, Dict, List

# (issue name, true level, [(title, description) x 6])
ISSUES = [
    # ---------------- L1: a standard runbook can fix these ----------------
    ("password", 0, [
        ("Okta password reset needed", "I need to reset my Okta password as it has expired."),
        ("Account locked after wrong attempts", "I typed my password wrong too many times and my account is locked."),
        ("Cannot log in this morning", "My login keeps failing and I think my password needs a reset."),
        ("Expired credentials", "The sign in page says my credentials expired and I cannot get in."),
        ("Locked out of my account", "I am locked out after the weekend and need someone to unlock it."),
        ("Forgot my passphrase", "I forgot the passphrase for my work account and cannot start my day."),
    ]),
    ("vpn", 0, [
        ("VPN keeps disconnecting", "The VPN client drops my connection a few minutes after I log in from home."),
        ("GlobalProtect tunnel error", "I get a tunnel error on GlobalProtect when I try to connect."),
        ("Cannot connect to VPN", "The VPN says authentication failed and I have already tried twice."),
        ("Remote access not working", "My remote access client will not connect to the company network from home."),
        ("Home connection to office network fails", "Working from home and the secure connection to the office keeps timing out for me."),
        ("Tunnel client certificate warning", "The tunnel client shows a certificate warning and refuses to connect."),
    ]),
    ("license", 0, [
        ("Slack licence request", "Please give me a Slack licence, my manager already approved it."),
        ("Need Jira access", "I need access to Jira for the new project, approval from my team lead attached."),
        ("Zoom Pro seat", "Requesting a Zoom Pro seat for customer calls, approved by my manager."),
        ("Software licence for design tool", "I need a licence for the design tool for my team project."),
        ("Seat for the issue tracking tool", "Requesting a seat for the issue tracker, my lead has approved it."),
        ("Paid account for team chat", "Could I get a paid account for the team chat app, approval is attached."),
    ]),
    ("peripheral", 0, [
        ("Printer not printing", "Nothing comes out of the office printer and my document sits in the queue."),
        ("Keyboard stopped working", "My keyboard stopped working this morning and I have tried another port."),
        ("Headset has no sound", "People cannot hear me on calls even though my headset is plugged in."),
        ("Monitor not detected", "My second monitor is not detected after I plugged in the cable."),
        ("Print jobs never come out", "Print jobs sent to the third floor machine never come out."),
        ("Colleagues cannot hear me", "Colleagues say my voice is silent in the team call."),
    ]),
    ("mail", 0, [
        ("Email not syncing on phone", "My work email stopped arriving on my phone since yesterday."),
        ("Outlook not updating", "Outlook shows old messages and the inbox does not refresh."),
        ("Shared inbox access", "Please add me to the shared inbox so I can reply as the team address."),
        ("Calendar invites missing", "Meeting requests from my manager are not appearing on my calendar."),
        ("Mail and calendar behind", "My calendar and mail on the iPhone are three days behind."),
        ("Permission to send from group address", "How do I get permission to send from the support group address."),
    ]),
    ("share", 0, [
        ("Shared drive missing", "The team folder on the server has vanished and the Z drive is gone."),
        ("Cannot open network folder", "I cannot open the finance folder on the network, it says access denied."),
        ("Map network drive", "Please help me map the shared drive on my new laptop."),
        ("File share not showing", "The shared folder does not show up on my computer any more."),
        ("Finance folder not mapped", "I cannot see the finance shared folder mapped on my PC any more."),
        ("Network location unavailable", "My network location says it is unavailable but my colleague can open it."),
    ]),
    ("newhire", 0, [
        ("New joiner setup", "A new colleague starts on Monday and needs a login and a laptop."),
        ("Onboarding request", "Please create accounts and email for the new hire starting next week."),
        ("Laptop for new employee", "We need a laptop and the standard apps for a new team member."),
        ("First day access", "A new starter needs access to our standard tools before their first day."),
        ("Accounts for interns", "Set up accounts and a computer for the three interns joining next week."),
        ("Welcome pack for joiner", "Please prepare the login and equipment for the person joining on the first."),
    ]),
    ("install", 0, [
        ("Software installation blocked", "My computer says I need an administrator to install a design tool."),
        ("Need admin rights to install", "I need temporary admin permission to install a plugin."),
        ("Install request", "Please install the approved PDF editor on my laptop."),
        ("Installer blocked", "The installer is blocked by a policy and I have manager approval."),
        ("Plugin installation permission", "Installer is blocked and I need permission to install the plugin."),
        ("Cannot add application", "I cannot add the application I need, it asks for an administrator."),
    ]),
    # ---------------- L2: needs an engineering team ----------------
    ("database", 1, [
        ("Postgres connection pool timeout", "Database connection pool exhausted. Queries time out and users see 504 errors."),
        ("Database deadlock", "We see a deadlock on the orders database and queries are blocked."),
        ("Too many connections on database", "The app returns gateway errors and the database says too many clients are connected."),
        ("Slow queries across the app", "Query latency on the production database is very high since this morning."),
        ("Reports timing out", "Reports are timing out and the pg server refuses new connections."),
        ("Data store refusing connections", "The data store refuses new connections and the web tier throws errors."),
    ]),
    ("k8s", 1, [
        ("Pod OOMKilled", "A pod keeps restarting with exit code 137 and a memory leak is suspected."),
        ("CrashLoopBackOff in production", "The service is in CrashLoopBackOff and the cluster keeps restarting it."),
        ("Memory leak in microservice", "A microservice uses more memory every hour until the container is killed."),
        ("Container keeps getting killed", "Our service container keeps getting killed because it runs out of memory."),
        ("Pod keeps restarting", "Pod keeps restarting every few minutes with exit code 137."),
        ("Workload evicted repeatedly", "The workload is evicted repeatedly on the production nodes."),
    ]),
    ("cert", 1, [
        ("Internal certificate expired", "The TLS certificate on our internal service expired and browsers show a warning."),
        ("SSL certificate renewal", "The SSL certificate for the customer portal expires tomorrow."),
        ("HTTPS warning on dashboard", "Browsers warn that the connection to our internal dashboard is not private."),
        ("Certificate not valid", "Clients reject the certificate on the API gateway as no longer valid."),
        ("Monitoring site certificate error", "The monitoring site shows an expired certificate error since this morning."),
        ("Secure connection failing for service", "Calls to the payment service fail because the secure connection is rejected."),
    ]),
    ("dns", 1, [
        ("Internal DNS not resolving", "Internal hostnames do not resolve for many users in the office."),
        ("Name resolution failure", "Several teams cannot resolve the intranet site by name."),
        ("Server not found for internal tools", "I can open sites by number but the internal tools by name say server not found."),
        ("DNS outage in building", "People across the floor cannot reach internal sites by name."),
        ("Wiki hostname not resolving", "Ping works with the address but the internal wiki hostname does not resolve."),
        ("Lookups failing for internal domain", "Lookups for our internal domain fail on every machine we tried."),
    ]),
    ("ci", 1, [
        ("CI pipeline failing", "The build pipeline fails because the build agents ran out of disk space."),
        ("Jenkins agent out of space", "Jenkins agents show no space left on device and jobs are queued."),
        ("Nightly build keeps failing", "The nightly build keeps failing because the machine runs out of room."),
        ("Build agents overloaded", "Build jobs are stuck and the runners are out of memory."),
        ("Job aborted on build node", "Jenkins job aborted with no space left on device on the build node."),
        ("Releases blocked by failing builds", "Our releases are blocked because every build fails on the shared workers."),
    ]),
    ("bucket", 1, [
        ("Cloud storage access denied", "The service gets AccessDenied when it writes to the storage bucket."),
        ("S3 permissions broken", "Uploads to the production bucket fail with a 403 after a policy change."),
        ("IAM policy problem", "A role lost permission to read the storage bucket and jobs are failing."),
        ("Upload script forbidden", "The upload script gets a forbidden response when writing to our cloud storage."),
        ("Storage write failing for service", "AccessDenied error when my service writes to the storage bucket."),
        ("Backups cannot be saved", "The nightly backups cannot be saved to the archive store, it rejects the credentials."),
    ]),
    ("outage", 1, [
        ("Network outage in building", "The whole third floor has no network and the switch looks down."),
        ("Wi-Fi down for everyone", "Wi-Fi is down for the entire office and nobody can connect."),
        ("Internet slow for all offices", "All offices report very slow internet since the morning."),
        ("Switch failure", "A core switch failed and several departments are offline."),
        ("Whole site offline", "The branch site lost its connection to head office completely."),
        ("Connectivity lost across campus", "Connectivity is lost across the campus and phones are also down."),
    ]),
    ("cluster", 1, [
        ("Cluster node down", "A node in the production cluster is down and workloads are rescheduling."),
        ("Server cluster degraded", "The server cluster is degraded and response times are very high."),
        ("Kernel panic on server", "A production server hit a kernel panic and rebooted twice."),
        ("Storage array alert", "The storage array reports failing disks and volumes are read only."),
        ("Hypervisor host unreachable", "A hypervisor host is unreachable and the virtual machines on it are offline."),
        ("Production hosts rebooting", "Production hosts are rebooting at random and services keep dropping."),
    ]),
]

# Distractor sentences. An L1 ticket may mention L2-type words and the other way round.
L1_TICKET_DISTRACTORS = [
    "I usually work with the database team but this is about my own account.",
    "Nothing to do with the cluster, it is only my laptop.",
    "Not urgent for the servers, it only affects me.",
]
L2_TICKET_DISTRACTORS = [
    "Some people suggested resetting a password but that did not help.",
    "A colleague tried the VPN login and it worked, so it is not that.",
    "I already raised a licence request earlier but this is different.",
]

URGENCY_L1 = (["low", "medium", "high", "critical"], [0.50, 0.35, 0.12, 0.03])
URGENCY_L2 = (["low", "medium", "high", "critical"], [0.10, 0.30, 0.35, 0.25])

WIDE_IMPACT_USERS = 30  # policy: a ticket that affects this many people is escalated


def policy_label(level: int, impacted_users: int) -> int:
    """The written labelling policy: engineering issues, or wide impact, go to L2."""
    return 1 if (level == 1 or impacted_users >= WIDE_IMPACT_USERS) else 0


def _impacted_users(rng: random.Random, level: int) -> int:
    if level == 0:
        return 1 if rng.random() < 0.70 else rng.randint(2, 6)
    # L2 issues: usually many people, sometimes only a few
    if rng.random() < 0.25:
        return rng.randint(1, 8)
    return max(2, int(math.exp(rng.uniform(math.log(5), math.log(200)))))


def generate_tickets(n: int, seed: int, split: str = "train", label_noise: float = 0.08) -> List[Dict[str, Any]]:
    """
    Make n synthetic tickets. split="train" uses phrasings 0-3, split="test" uses 4-5.
    Each ticket has the fields the agent expects, plus "label" (0 = L1, 1 = L2).
    """
    if split not in ("train", "test"):
        raise ValueError("split must be 'train' or 'test'")
    rng = random.Random(seed)
    phrasing_ids = [0, 1, 2, 3] if split == "train" else [4, 5]

    tickets = []
    for i in range(n):
        name, level, phrasings = ISSUES[rng.randrange(len(ISSUES))]
        title, description = phrasings[rng.choice(phrasing_ids)]
        if rng.random() < 0.15:
            extra = rng.choice(L1_TICKET_DISTRACTORS if level == 0 else L2_TICKET_DISTRACTORS)
            description = f"{description} {extra}"

        urgencies, weights = URGENCY_L1 if level == 0 else URGENCY_L2
        urgency = rng.choices(urgencies, weights)[0]
        users = _impacted_users(rng, level)
        asset = "verified" if rng.random() < 0.9 else "unverified"

        label = policy_label(level, users)
        if rng.random() < label_noise:
            label = 1 - label

        tickets.append({
            "ticket_id": f"SYN-{seed}-{i:04d}",
            "issue": name,
            "title": title,
            "description": description,
            "urgency": urgency,
            "asset_status": asset,
            "impacted_users": users,
            "label": label,
        })
    return tickets

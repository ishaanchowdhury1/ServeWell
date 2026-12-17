"""
Evaluation queries for the retrieval benchmark.

There are 30 runbooks (RB-101 to RB-130) and two queries for each one:
  - DEV_QUERIES:  used while building and choosing the retrieval settings
  - TEST_QUERIES: used only to report the final numbers; never used to tune anything

All queries were written by the project author, not taken from real tickets.
They are paraphrases of how people describe a problem, and they often avoid the
exact words used in the runbook. The numbers are still only a small, synthetic
benchmark and say little about real-world accuracy.
"""

DEV_QUERIES = [
    ("My remote access client keeps dropping the connection right after I log in from home", "RB-101"),
    ("I typed my password wrong too many times and now my account is blocked", "RB-102"),
    ("The app is returning gateway errors and the database says too many clients are connected", "RB-103"),
    ("Our service container keeps getting killed and restarting because it runs out of memory", "RB-104"),
    ("A laptop nobody recognises appeared on the network with an unknown hardware address", "RB-105"),
    ("I need a paid seat for the team chat tool and the project tracker", "RB-106"),
    ("My work messages stopped arriving on my phone since yesterday", "RB-107"),
    ("Can you add me to the team's common inbox so I can reply as the team address", "RB-108"),
    ("Nothing comes out of the office printer and my document just sits in the line", "RB-109"),
    ("My laptop will not join the office wireless network and keeps asking for credentials", "RB-110"),
    ("My laptop only lasts twenty minutes unplugged and the bottom is bulging", "RB-111"),
    ("I got a new phone and can no longer approve the login prompts", "RB-112"),
    ("People cannot hear me on calls even though my headset is plugged in", "RB-113"),
    ("Windows says I have almost no storage left and I cannot save files", "RB-114"),
    ("The laptop starts with a blue screen asking for a long recovery code before booting", "RB-115"),
    ("Browsers warn that the connection to our internal dashboard is not private because it lapsed", "RB-116"),
    ("I can open sites by number but the internal tools by name say server not found", "RB-117"),
    ("Pushing code is rejected with a message that I do not have rights to the project", "RB-118"),
    ("The nightly build keeps failing because the machine runs out of room", "RB-119"),
    ("The upload script gets a forbidden response when writing to our cloud storage folder", "RB-120"),
    ("The monthly security patch downloaded but the computer keeps rolling back after restart", "RB-121"),
    ("My virtual workstation freezes for ten seconds every few minutes when I scroll", "RB-122"),
    ("The team folder on the server has vanished from my computer and the Z drive is gone", "RB-123"),
    ("An email that looked like it came from the finance head asked for gift cards and I opened the attachment", "RB-124"),
    ("My phone says it is not compliant and I cannot get my work apps", "RB-125"),
    ("Meeting requests from my manager are not appearing on my schedule", "RB-126"),
    ("I need to install a design tool but my computer says I need an administrator", "RB-127"),
    ("A new colleague starts on Monday and needs a login and a laptop", "RB-128"),
    ("My computer is crawling and the fan is very loud all day", "RB-129"),
    ("The spreadsheet freezes the moment I open it and says it is not responding", "RB-130"),
]

TEST_QUERIES = [
    ("Cannot reach company network from home, the tunnel client shows a certificate problem", "RB-101"),
    ("Locked out after the weekend, the sign in page says my credentials expired", "RB-102"),
    ("Reports are timing out and the pg server refuses new connections", "RB-103"),
    ("Pod keeps restarting every few minutes with exit code 137", "RB-104"),
    ("Security alert: unregistered hardware plugged into the conference room switch", "RB-105"),
    ("Requesting a seat for the issue tracking tool, approval from my team lead attached", "RB-106"),
    ("My calendar and mail on the iPhone are three days behind", "RB-107"),
    ("How do I get permission to send from the support group address", "RB-108"),
    ("Print jobs sent to the third floor machine never come out", "RB-109"),
    ("Wi-Fi in building B keeps rejecting my login even though I just changed my details", "RB-110"),
    ("My charger is plugged in but the percentage keeps falling and the laptop gets very hot", "RB-111"),
    ("I lost my phone on the train and need to set up two-step login again", "RB-112"),
    ("Colleagues say my voice is silent in the team call", "RB-113"),
    ("Only 2 GB free on drive C and updates will not install", "RB-114"),
    ("Laptop is asking me to enter a 48 digit key at startup after a bios update", "RB-115"),
    ("The monitoring site shows an expired certificate error since this morning", "RB-116"),
    ("Ping works with the address but the internal wiki hostname does not resolve", "RB-117"),
    ("Permission denied (publickey) when cloning the repo", "RB-118"),
    ("Jenkins job aborted with no space left on device on the build node", "RB-119"),
    ("AccessDenied error when my service writes to the storage bucket", "RB-120"),
    ("The latest update fails at 30 percent and the PC restarts in a loop", "RB-121"),
    ("Remote session lags and the cursor jumps whenever I connect over the VPN", "RB-122"),
    ("I cannot see the finance shared folder mapped on my PC any more", "RB-123"),
    ("Received a suspicious message with a link to reset my password from an unknown sender", "RB-124"),
    ("Company portal app will not enrol my tablet and fails at the last step", "RB-125"),
    ("Room booking invitations I accept do not show in my diary", "RB-126"),
    ("Installer is blocked and I need temporary admin permission to install the plugin", "RB-127"),
    ("Set up accounts and a computer for the three interns joining next week", "RB-128"),
    ("Everything on my PC takes forever to open and the processor is always at 100 percent", "RB-129"),
    ("Excel keeps crashing and a macro is blocked when I open the monthly report", "RB-130"),
]

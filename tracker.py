import requests
import time
import json
import os
from datetime import datetime, timezone

# ============================================================
# ROBLOX → DISCORD PRESENCE TRACKER
# ============================================================

ROBLOX_USERNAME = "patryunicorn2012"

# Put your NEW regenerated Discord webhook here
DISCORD_WEBHOOK = "https://discord.com/api/webhooks/1570520302318915746/ycyJ7KKP9IMSIqzMhSfSAA3-dYdTFVcVls-rvIlhepldDW7gbDbUP3k_b0d3bMInQVLZ"

# How often to check Roblox
CHECK_INTERVAL = 30

# File used to remember the previous status
DATA_FILE = "roblox_presence_state.json"


# ============================================================
# ROBLOX API
# ============================================================

HEADERS = {
    "User-Agent": "RobloxPresenceTracker/1.0"
}


def find_roblox_user(username):

    url = "https://users.roblox.com/v1/usernames/users"

    payload = {
        "usernames": [username],
        "excludeBannedUsers": False
    }

    response = requests.post(
        url,
        json=payload,
        headers=HEADERS,
        timeout=15
    )

    response.raise_for_status()

    data = response.json()

    if not data.get("data"):
        return None

    return data["data"][0]


def get_presence(user_id):

    url = "https://presence.roblox.com/v1/presence/users"

    payload = {
        "userIds": [user_id]
    }

    response = requests.post(
        url,
        json=payload,
        headers=HEADERS,
        timeout=15
    )

    response.raise_for_status()

    data = response.json()

    if not data.get("userPresences"):
        return None

    return data["userPresences"][0]


# ============================================================
# PRESENCE TYPES
# ============================================================

def get_status(presence):

    if presence is None:
        return {
            "type": -1,
            "status": "UNKNOWN",
            "emoji": "⚠️"
        }

    presence_type = presence.get("userPresenceType")

    if presence_type == 0:
        return {
            "type": 0,
            "status": "OFFLINE",
            "emoji": "🔴"
        }

    elif presence_type == 1:
        return {
            "type": 1,
            "status": "ONLINE",
            "emoji": "🟢"
        }

    elif presence_type == 2:
        return {
            "type": 2,
            "status": "IN GAME",
            "emoji": "🎮"
        }

    elif presence_type == 3:
        return {
            "type": 3,
            "status": "IN ROBLOX STUDIO",
            "emoji": "🛠️"
        }

    return {
        "type": presence_type,
        "status": f"UNKNOWN ({presence_type})",
        "emoji": "❔"
    }


# ============================================================
# DISCORD
# ============================================================

def send_discord(title, description, fields=None):

    embed = {
        "title": title,
        "description": description,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "footer": {
            "text": f"Roblox Presence Tracker • {ROBLOX_USERNAME}"
        }
    }

    if fields:
        embed["fields"] = []

        for name, value in fields:
            embed["fields"].append({
                "name": name,
                "value": str(value),
                "inline": False
            })

    payload = {
        "embeds": [embed]
    }

    try:

        response = requests.post(
            DISCORD_WEBHOOK,
            json=payload,
            timeout=15
        )

        if response.status_code not in (200, 204):

            print(
                f"❌ Discord error "
                f"{response.status_code}: {response.text}"
            )

        else:

            print("✅ Discord notification sent.")

    except Exception as error:

        print(f"❌ Discord connection error: {error}")


# ============================================================
# SAVE STATE
# ============================================================

def save_state(state):

    with open(
        DATA_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            state,
            file,
            indent=4,
            ensure_ascii=False
        )


# ============================================================
# LOAD STATE
# ============================================================

def load_state():

    if not os.path.exists(DATA_FILE):
        return None

    try:

        with open(
            DATA_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except Exception:

        return None


# ============================================================
# CREATE STATE
# ============================================================

def make_state(presence):

    status = get_status(presence)

    return {
        "presence_type": status["type"],
        "status": status["status"],
        "last_location": (
            presence.get("lastLocation")
            if presence else None
        ),
        "place_id": (
            presence.get("placeId")
            if presence else None
        ),
        "universe_id": (
            presence.get("universeId")
            if presence else None
        ),
        "last_online": (
            presence.get("lastOnline")
            if presence else None
        )
    }


# ============================================================
# SEND PRESENCE CHANGE
# ============================================================

def notify_change(old_state, new_state, presence):

    old_status = old_state["status"]
    new_status = new_state["status"]

    emoji = get_status(presence)["emoji"]

    fields = [
        (
            "Previous Status",
            old_status
        ),
        (
            "New Status",
            f"{emoji} {new_status}"
        )
    ]

    # Roblox gives a public location string for some presence
    # responses, such as the experience being played.
    if presence:

        last_location = presence.get("lastLocation")

        if last_location:
            fields.append(
                (
                    "Experience / Location",
                    last_location
                )
            )

        place_id = presence.get("placeId")

        if place_id:
            fields.append(
                (
                    "Place ID",
                    place_id
                )
            )

        universe_id = presence.get("universeId")

        if universe_id:
            fields.append(
                (
                    "Universe ID",
                    universe_id
                )
            )

    title = f"{emoji} Roblox Status Changed"

    description = (
        f"**{ROBLOX_USERNAME}** changed status.\n\n"
        f"**{old_status} → {new_status}**"
    )

    send_discord(
        title,
        description,
        fields
    )


# ============================================================
# START
# ============================================================

def main():

    print()
    print("=" * 60)
    print("        ROBLOX → DISCORD PRESENCE TRACKER")
    print("=" * 60)
    print()

    print(f"Target:  {ROBLOX_USERNAME}")
    print(f"Check:   every {CHECK_INTERVAL} seconds")
    print()

    if (
        not DISCORD_WEBHOOK
        or DISCORD_WEBHOOK ==
        "PASTE_NEW_DISCORD_WEBHOOK_HERE"
    ):

        print("❌ Discord webhook is not configured.")
        print()
        print(
            "Generate a NEW Discord webhook and paste it into"
        )
        print(
            "DISCORD_WEBHOOK near the top of this file."
        )

        return

    # --------------------------------------------------------
    # FIND USER
    # --------------------------------------------------------

    print("🔎 Looking up Roblox account...")

    try:

        user = find_roblox_user(
            ROBLOX_USERNAME
        )

    except Exception as error:

        print(
            f"❌ Could not contact Roblox: {error}"
        )

        return

    if not user:

        print("❌ Roblox user not found.")
        return

    user_id = user["id"]

    print(
        f"✅ Username: {user.get('name')}"
    )

    print(
        f"✅ User ID: {user_id}"
    )

    print()

    # --------------------------------------------------------
    # LOAD PREVIOUS STATE
    # --------------------------------------------------------

    previous_state = load_state()

    # --------------------------------------------------------
    # TRACK FOREVER
    # --------------------------------------------------------

    while True:

        try:

            presence = get_presence(
                user_id
            )

            current_state = make_state(
                presence
            )

            current_status = get_status(
                presence
            )

            # ================================================
            # FIRST RUN
            # ================================================

            if previous_state is None:

                save_state(
                    current_state
                )

                previous_state = current_state

                print(
                    f"[{datetime.now().strftime('%H:%M:%S')}] "
                    f"{current_status['emoji']} "
                    f"{current_status['status']}"
                )

                send_discord(
                    "🟢 Roblox Tracker Started",
                    (
                        f"Now monitoring the public presence "
                        f"of **{ROBLOX_USERNAME}**."
                    ),
                    [
                        (
                            "Current Status",
                            f"{current_status['emoji']} "
                            f"{current_status['status']}"
                        ),
                        (
                            "Roblox User ID",
                            user_id
                        )
                    ]
                )

            # ================================================
            # STATUS CHANGED
            # ================================================

            elif (
                current_state["presence_type"]
                != previous_state["presence_type"]
            ):

                print()
                print("🚨 STATUS CHANGE!")

                print(
                    f"Old: {previous_state['status']}"
                )

                print(
                    f"New: {current_state['status']}"
                )

                notify_change(
                    previous_state,
                    current_state,
                    presence
                )

                save_state(
                    current_state
                )

                previous_state = current_state

            # ================================================
            # SAME STATUS
            # ================================================

            else:

                print(
                    f"[{datetime.now().strftime('%H:%M:%S')}] "
                    f"{current_status['emoji']} "
                    f"{current_status['status']}"
                )

        except requests.RequestException as error:

            print(
                f"[{datetime.now().strftime('%H:%M:%S')}] "
                f"⚠️ Roblox API error: {error}"
            )

        except KeyboardInterrupt:

            print()
            print("🛑 Tracker stopped.")
            break

        except Exception as error:

            print(
                f"[{datetime.now().strftime('%H:%M:%S')}] "
                f"⚠️ Unexpected error: {error}"
            )

        time.sleep(
            CHECK_INTERVAL
        )


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    main()

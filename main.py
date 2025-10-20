import re
from pyrogram import Client, filters
from pyrogram.types import ChatPermissions, InlineKeyboardMarkup, InlineKeyboardButton
from pymongo import MongoClient
from config import API_ID, API_HASH, BOT_TOKEN, MONGO_URI, GROUP_LINK

app = Client("BioLinkBot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)
mongo = MongoClient(MONGO_URI)
db = mongo["BioLinkBot"]["warnings"]

LINK_PATTERN = re.compile(r"(https?://|t\.me/|@)")

# --- Start Command ---
@app.on_message(filters.command("start") & filters.private)
async def start_command(client, message):
    buttons = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("Help ⚡", callback_data="help")],
            [InlineKeyboardButton("Join Group 🌐", url=GROUP_LINK)]
        ]
    )
    await message.reply_text(
        f"👋 Hello {message.from_user.first_name}!\n\n"
        "I am Bio Link Warning Bot. I will warn users if their bio contains links and mute them after 4 warnings.\n\n"
        "Click below buttons for help or join the group.",
        reply_markup=buttons
    )

# --- Help Command ---
@app.on_message(filters.command("help") & filters.private)
async def help_command(client, message):
    buttons = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("Start ⚡", callback_data="start")],
            [InlineKeyboardButton("Join Group 🌐", url=GROUP_LINK)]
        ]
    )
    await message.reply_text(
        "🛠️ **Bot Commands:**\n\n"
        "/start - Start the bot\n"
        "/help - Show this help message\n\n"
        "The bot monitors group members’ bios and warns/mutes if links are found.",
        reply_markup=buttons
    )

# --- Callback Query Handler ---
@app.on_callback_query()
async def button_callback(client, callback_query):
    data = callback_query.data
    if data == "help":
        await help_command(client, callback_query.message)
    elif data == "start":
        await start_command(client, callback_query.message)

# --- User Joined Handler ---
@app.on_message(filters.new_chat_members)
async def on_new_member(client, message):
    for user in message.new_chat_members:
        try:
            bio = (await client.get_users(user.id)).bio or ""
            if LINK_PATTERN.search(bio):
                db.update_one({"user_id": user.id}, {"$set": {"warnings": 0, "muted": False}}, upsert=True)
                await message.reply_text(
                    f"⚠️ {user.mention}, apne bio se link hatao warna mute kar diya jayega!"
                )
        except Exception as e:
            print(f"Error checking bio: {e}")

# --- Message Check Handler ---
@app.on_message(filters.text & filters.group)
async def check_bio_message(client, message):
    user = message.from_user
    if not user:
        return

    try:
        bio = (await client.get_users(user.id)).bio or ""
        user_data = db.find_one({"user_id": user.id}) or {"warnings": 0, "muted": False}

        if LINK_PATTERN.search(bio):
            if user_data["muted"]:
                return

            user_data["warnings"] += 1
            if user_data["warnings"] >= 4:
                await client.restrict_chat_member(
                    message.chat.id,
                    user.id,
                    ChatPermissions(can_send_messages=False)
                )
                user_data["muted"] = True
                await message.reply_text(
                    f"🔇 {user.mention} mute kar diya gaya! Bio se link hatao unmute hone ke liye."
                )
            else:
                await message.reply_text(
                    f"⚠️ Warning {user_data['warnings']}/3 — Bio se link hatao warna mute ho jaoge."
                )
            db.update_one({"user_id": user.id}, {"$set": user_data}, upsert=True)

        else:
            if user_data.get("muted"):
                await client.restrict_chat_member(
                    message.chat.id,
                    user.id,
                    ChatPermissions(can_send_messages=True)
                )
                db.update_one({"user_id": user.id}, {"$set": {"warnings": 0, "muted": False}})
                await message.reply_text(
                    f"✅ {user.mention} — Bio clean mil gaya, ab aap message bhej sakte ho!"
                )

    except Exception as e:
        print(f"Error processing message: {e}")

print("🚀 Bio Link Warning Bot started successfully!")

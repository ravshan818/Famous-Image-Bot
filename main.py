import asyncio
import logging
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import random

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = "8235956425:AAEgo_KPe76YywG9KIt9HIWXOifE1bHYcQU"
CHANNEL_ID = "-1002593091032"  # Kanalingiz username yoki ID

bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# Kunlik temalar ro'yxati
THEMES = [
    "🌅 Quyosh chiqishi",
    "🏙️ Shahar manzarasi",
    "🌸 Tabiat go'zalligi",
    "🍽️ Mazali taom",
    "👥 Insonlar",
    "🐾 Hayvonlar",
    "⚫ Qora-oq",
    "🌈 Ranglar",
    "🏛️ Arxitektura",
    "🚗 Transport",
    "💧 Suv",
    "🔥 Olov",
    "🌙 Tungi manzara",
    "🎨 San'at",
    "☕ Kundalik hayot",
    "🌲 O'rmon",
    "⛰️ Tog'lar",
    "🌊 Dengiz",
    "🌺 Gullar",
    "🎭 Ijodkorlik"
]

# Ma'lumotlar saqlash
daily_theme = {"theme": "", "date": None}
submissions = {}  # {user_id: {"photo": file_id, "caption": text}}
votes = {}  # {user_id: voted_for_user_id}
admins = []  # Admin user ID lar


class PhotoStates(StatesGroup):
    waiting_for_photo = State()


def get_today_theme():
    """Bugungi temani olish"""
    today = datetime.now().date()
    if daily_theme["date"] != today:
        # Yangi kun - yangi tema
        daily_theme["theme"] = random.choice(THEMES)
        daily_theme["date"] = today
    return daily_theme["theme"]


@dp.message(CommandStart())
async def cmd_start(message: Message):
    """Start komandasi"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📷 Bugungi tema", callback_data="today_theme")],
        [InlineKeyboardButton(text="📤 Foto yuborish", callback_data="submit_photo")],
        [InlineKeyboardButton(text="🏆 Natijalarni ko'rish", callback_data="view_results")],
        [InlineKeyboardButton(text="📊 Mening statistikam", callback_data="my_stats")]
    ])

    await message.answer(
        "📸 <b>Daily Photo Contest Bot</b>\n\n"
        "Har kuni yangi tema - siz foto yuborasiz!\n"
        "Eng ko'p ovoz to'plagan foto g'olib bo'ladi! 🏆\n\n"
        "Qanday ishlaydi:\n"
        "1️⃣ Bugungi temani ko'ring\n"
        "2️⃣ Tema bo'yicha foto tashlang\n"
        "3️⃣ Boshqalarning fotolariga ovoz bering\n"
        "4️⃣ G'oliblar e'lon qilinadi!\n\n"
        f"🔔 Kanal: {CHANNEL_ID}",
        parse_mode="HTML",
        reply_markup=keyboard
    )


@dp.callback_query(F.data == "today_theme")
async def show_today_theme(callback: CallbackQuery):
    """Bugungi temani ko'rsatish"""
    theme = get_today_theme()
    await callback.message.answer(
        f"📅 <b>Bugungi tema:</b>\n\n"
        f"🎯 {theme}\n\n"
        f"Ushbu tema bo'yicha o'z fotolaringizni yuboring!",
        parse_mode="HTML"
    )
    await callback.answer()


@dp.callback_query(F.data == "submit_photo")
async def start_submission(callback: CallbackQuery, state: FSMContext):
    """Foto yuborish boshlash"""
    user_id = callback.from_user.id

    if user_id in submissions:
        await callback.answer("❌ Siz bugun allaqachon foto yuborgansiz!", show_alert=True)
        return

    theme = get_today_theme()
    await callback.message.answer(
        f"📸 <b>Foto yuborish</b>\n\n"
        f"Tema: {theme}\n\n"
        f"Iltimos, tema bo'yicha fotongizni yuboring:",
        parse_mode="HTML"
    )
    await state.set_state(PhotoStates.waiting_for_photo)
    await callback.answer()


@dp.message(PhotoStates.waiting_for_photo, F.photo)
async def receive_photo(message: Message, state: FSMContext):
    """Foto qabul qilish"""
    user_id = message.from_user.id
    photo = message.photo[-1].file_id
    caption = message.caption or ""

    # Fotosuratni saqlash
    submissions[user_id] = {
        "photo": photo,
        "caption": caption,
        "user": message.from_user.full_name,
        "username": message.from_user.username or "no_username"
    }

    await message.answer(
        "✅ Fotongiz qabul qilindi!\n\n"
        "Foto kanalga yuborildi va ovoz berish boshlandi! 🎉\n\n"
        "Boshqa fotosuratlarni ko'rish va ovoz berish uchun kanalga o'ting.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📺 Kanalga o'tish", url=f"https://t.me/{CHANNEL_ID[1:]}")]
        ])
    )

    # Kanalga yuborish (poll bilan)
    try:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="👍 Ovoz berish", callback_data=f"vote_{user_id}")]
        ])

        theme = get_today_theme()
        await bot.send_photo(
            chat_id=CHANNEL_ID,
            photo=photo,
            caption=f"📸 <b>{theme}</b>\n\n"
                    f"📝 {caption}\n\n"
                    f"👤 Muallif: {message.from_user.full_name}\n\n"
                    f"❤️ Ovozlar: 0",
            parse_mode="HTML",
            reply_markup=keyboard
        )
    except Exception as e:
        logging.error(f"Kanalga yuborishda xato: {e}")
        await message.answer("⚠️ Kanalga yuborishda muammo yuz berdi.")

    await state.clear()


@dp.callback_query(F.data.startswith("vote_"))
async def vote_photo(callback: CallbackQuery):
    """Fotoga ovoz berish"""
    voter_id = callback.from_user.id
    target_user_id = int(callback.data.split("_")[1])

    # O'z fotosiga ovoz bermaslik
    if voter_id == target_user_id:
        await callback.answer("❌ O'z fotongizga ovoz bera olmaysiz!", show_alert=True)
        return

    # Ovoz berish yoki o'zgartirish
    if voter_id in votes:
        old_vote = votes[voter_id]
        if old_vote == target_user_id:
            await callback.answer("✅ Siz allaqachon bu fotoga ovoz bergansiz!", show_alert=True)
            return

    votes[voter_id] = target_user_id

    # Ovozlar sonini hisoblash
    vote_count = sum(1 for v in votes.values() if v == target_user_id)

    await callback.answer(f"✅ Ovozingiz qabul qilindi! Jami: {vote_count}", show_alert=True)


@dp.callback_query(F.data == "view_results")
async def view_results(callback: CallbackQuery):
    """Natijalarni ko'rish"""
    if not submissions:
        await callback.answer("❌ Hozircha hech kim foto yubormagan!", show_alert=True)
        return

    # Ovozlarni hisoblash
    results = {}
    for user_id in submissions.keys():
        vote_count = sum(1 for v in votes.values() if v == user_id)
        results[user_id] = vote_count

    # Saralash
    sorted_results = sorted(results.items(), key=lambda x: x[1], reverse=True)

    text = "🏆 <b>Bugungi natijalar:</b>\n\n"
    theme = get_today_theme()
    text += f"📅 Tema: {theme}\n\n"

    medals = ["🥇", "🥈", "🥉"]
    for i, (user_id, vote_count) in enumerate(sorted_results[:10]):
        medal = medals[i] if i < 3 else f"{i + 1}."
        user_name = submissions[user_id]["user"]
        text += f"{medal} {user_name} - {vote_count} ovoz\n"

    text += f"\n📊 Jami ishtirokchilar: {len(submissions)}"

    await callback.message.answer(text, parse_mode="HTML")
    await callback.answer()


@dp.callback_query(F.data == "my_stats")
async def my_stats(callback: CallbackQuery):
    """Foydalanuvchi statistikasi"""
    user_id = callback.from_user.id

    # Bugungi ovozlar
    my_votes = sum(1 for v in votes.values() if v == user_id)
    submitted = "✅ Ha" if user_id in submissions else "❌ Yo'q"

    await callback.message.answer(
        f"📊 <b>Sizning statistikangiz:</b>\n\n"
        f"📸 Bugun foto yuborgan: {submitted}\n"
        f"❤️ Olingan ovozlar: {my_votes}\n"
        f"👥 Jami ishtirokchilar: {len(submissions)}",
        parse_mode="HTML"
    )
    await callback.answer()


@dp.message(Command("newday"))
async def new_day_admin(message: Message):
    """Yangi kun (faqat admin)"""
    if message.from_user.id not in admins:
        await message.answer("❌ Bu buyruq faqat adminlar uchun!")
        return

    # Ma'lumotlarni tozalash
    submissions.clear()
    votes.clear()
    daily_theme["theme"] = random.choice(THEMES)
    daily_theme["date"] = datetime.now().date()

    await message.answer(
        f"✅ Yangi kun boshlandi!\n\n"
        f"📅 Yangi tema: {daily_theme['theme']}"
    )


@dp.message(Command("addadmin"))
async def add_admin(message: Message):
    """Admin qo'shish (bot yaratuvchisi uchun)"""
    # Birinchi admin o'zini qo'shadi
    user_id = message.from_user.id
    if user_id not in admins:
        admins.append(user_id)
        await message.answer("✅ Siz admin sifatida qo'shildingiz!")
    else:
        await message.answer("ℹ️ Siz allaqachon adminsiz!")


async def main():
    """Botni ishga tushirish"""
    print("📸 Photo Contest Bot ishga tushdi...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
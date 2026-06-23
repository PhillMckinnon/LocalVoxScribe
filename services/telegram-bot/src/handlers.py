import os
from aiogram import Router, types, F, Bot  # <--- Add 'Bot' here
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder

from shared.db_manager import get_user_prompts
from shared.rabbitmq_utils import publish_message

router = Router()


@router.message(Command("start"))
async def cmd_start(msg: types.Message):
    await msg.answer(
        "👋 Hello! Send me any audio, voice note, or video.\n\n"
    )


@router.message(F.document | F.video | F.audio | F.voice)
async def handle_uploads(message: types.Message, bot: Bot):
    media = message.document or message.video or message.audio or message.voice
    file_id = media.file_id

    short_id = file_id[:25]

    file_info = await bot.get_file(file_id)

    file_name = getattr(media, 'file_name', 'media')
    save_path = os.path.join("/app/storage/raw_media", f"{file_id}_{file_name}")

    await bot.download_file(file_info.file_path, save_path)

    builder = InlineKeyboardBuilder()
    builder.button(text="Standard Summary", callback_data=f"proc:s:{short_id}")
    builder.button(text="Action Items", callback_data=f"proc:a:{short_id}")
    builder.button(text="✨ Custom Prompts", callback_data=f"list:{short_id}")
    builder.adjust(2)

    await message.answer(
        "✅ File received! How should I process it?",
        reply_markup=builder.as_markup()
    )



@router.callback_query(F.data.startswith("back:"))
async def back_to_main_options(callback: types.CallbackQuery):
    file_id = callback.data.split(":")[1]
    builder = InlineKeyboardBuilder()
    builder.button(text="Standard Summary", callback_data=f"proc:s:{file_id}")
    builder.button(text="Action Items", callback_data=f"proc:a:{file_id}")
    builder.button(text="✨ Custom Prompts", callback_data=f"list:{file_id}")
    builder.adjust(2)

    await callback.message.edit_text(
        "File received! How should I process it?",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("list:"))
async def list_custom_prompts(callback: types.CallbackQuery):
    await callback.answer()

    file_id = callback.data.split(":")[1]

    user_id = "admin"

    try:
        user_prompts = get_user_prompts(user_id)
    except Exception as e:
        print(f"DB Error: {e}")
        return await callback.message.answer("❌ Error accessing custom prompts.")

    builder = InlineKeyboardBuilder()

    if not user_prompts:
        return await callback.message.answer("No custom prompts found. Create them in the Desktop app!")

    for p_name, p_content in user_prompts:
        builder.button(text=p_name, callback_data=f"proc:c_{p_name}:{file_id}")

    builder.button(text="⬅️ Back", callback_data=f"back:{file_id}")
    builder.adjust(1)

    await callback.message.edit_text(
        "✨ **Custom Prompts**\nSelect an instruction set:",
        reply_markup=builder.as_markup()
    )
@router.callback_query(F.data.startswith("proc:"))
async def start_processing(callback: types.CallbackQuery):
    try:
        data_parts = callback.data.split(":")
        p_type = data_parts[1]
        short_id = data_parts[2]
    except (IndexError, ValueError):
        return await callback.answer("❌ Error: Invalid data format.")

    prompt_instructions = {
        "s": "Summarize the following transcript concisely:",
        "a": "Extract a bulleted list of action items and deadlines from this transcript:"
    }

    if p_type in prompt_instructions:
        final_instruction = prompt_instructions[p_type]
    else:
        from shared.db_manager import get_prompt_content
        final_instruction = get_prompt_content("admin", p_type)


    save_dir = "/app/storage/raw_media"
    actual_file = next((f for f in os.listdir(save_dir) if f.startswith(short_id)), None)

    if not actual_file:
        return await callback.answer("❌ File missing. Please re-upload.", show_alert=True)

    task_data = {
        "user_id": callback.from_user.id,
        "chat_id": callback.message.chat.id,
        "file_path": os.path.join(save_dir, actual_file),
        "custom_prompt": final_instruction
    }

    try:
        publish_message("media_tasks", task_data)
        mode_name = "Summary" if p_type == "s" else "Action Items"
        await callback.message.edit_text(
            f"🚀 **Processing Started ({mode_name})**\n\n"
            "Ollama is working on it. I will message you here automatically when it's done!"
        )
    except Exception as e:
        print(f"RabbitMQ Publish Error: {e}")
        await callback.answer("❌ Queue Error.", show_alert=True)
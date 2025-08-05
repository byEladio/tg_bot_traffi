from database.requests import tasks


async def task_info(id):
    task = await tasks.get_task(id)
    text = (f"📌 {task.title}\n"
            f"Опис: {task.description}\n"
            f"Винагорода: {task.reward}\n")
    if task.channel_id:
        text += f"ид канала: {task.channel_id}\n"
    if task.channel_url:
        text += f"url канала: {task.channel_url}\n"
    if task.registration_url:
        text += f"url сайта: {task.registration_url}\n"
    return text


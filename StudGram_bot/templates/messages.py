from datetime import datetime
from typing import List, Dict
from models.user import User, UserStatus, UserRole
from services.calendar_service import CalendarService

class MessageTemplates:
    """Шаблоны сообщений"""
    
    @staticmethod
    def get_main_menu(user: User) -> str:
        """Главное меню в соответствии со статусом заявки"""
        if user.application_approved and user.status == UserStatus.APPROVED:
            return """Главное меню StudGram

Доступные команды:
• Расписание
• Дисциплины 
• Чат-бот 🤖
• Мой профиль"""
        else:
            return """Добро пожаловать в StudGram

Ваша заявка находится на рассмотрении администрации учебного заведения.

Доступные команды:
• Мой статус - проверка статуса заявки
• Мой профиль - ваши регистрационные данные

После подтверждения заявки откроется доступ ко всем функциям платформы."""
    
    @staticmethod
    def get_schedule_menu() -> str:
        """Меню выбора расписания"""
        return "📚 Выберите расписание:"
    
    @staticmethod
    def get_calendar(calendar_days: List[Dict], current_month: datetime) -> str:
        """Форматирование календаря"""
        month_names = [
            "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
            "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
        ]
        
        month_name = month_names[current_month.month - 1]
        year = current_month.year
        
        calendar_text = f"🗓️ Календарь на {month_name} {year} года:\n\n"
        calendar_text += "Пн Вт Ср Чт Пт Сб Вс\n"
        
        first_day_weekday = current_month.weekday()
        calendar_text += "   " * first_day_weekday
        
        for day_data in calendar_days:
            day = day_data['day']
            is_study = day_data['is_study']
            is_today = day_data['is_today']
            
            if is_today:
                calendar_text += f"[{day:2d}] "
            elif is_study:
                calendar_text += f" {day:2d}  "
            else:
                calendar_text += f"({day:2d}) "
            
            if day_data['weekday'] == 6:
                calendar_text += "\n"
        
        calendar_text += "\n\n📝 Обозначения:"
        calendar_text += "\n• 12  - учебный день"
        calendar_text += "\n• (12) - выходной день" 
        calendar_text += "\n• [12] - сегодняшний день"
        calendar_text += "\n\nВыберите действие:"
        calendar_text += "\n• Введите дату в формате ДД.ММ.ГГГГ (например, 15.12.2024)"
        calendar_text += "\n• 'Предыдущий месяц' - перейти к предыдущему месяцу"
        calendar_text += "\n• 'Следующий месяц' - перейти к следующему месяцу"
        calendar_text += "\n• 'Сегодня' - выбрать сегодняшнюю дату"
        calendar_text += "\n• 'Назад' - вернуться в главное меню"
        
        return calendar_text
    
    @staticmethod
    def get_schedule(schedule: List[dict], date: datetime) -> str:
        """Форматирование расписания"""
        day_names = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
        day_name = day_names[date.weekday()]
        date_str = date.strftime("%d.%m.%Y")
        
        schedule_text = f"📚 Расписание на {date_str} ({day_name}):\n\n"
        
        if not schedule:
            schedule_text += "🎉 Пар нет! Отличный день для отдыха или самообразования."
        else:
            for i, lesson in enumerate(schedule, 1):
                schedule_text += f"{i}. {lesson['subject']}\n"
                if lesson.get('teacher'):
                    schedule_text += f"   👨‍🏫 Преподаватель: {lesson['teacher']}\n"
                schedule_text += f"   ⏰ Время: {lesson['time']}\n"
                if lesson.get('room'):
                    schedule_text += f"   🏫 Аудитория: {lesson['room']}\n"
                if lesson.get('online_link'):
                    schedule_text += f"   🔗 Ссылка: {lesson['online_link']}\n"
                schedule_text += "\n"
        
        schedule_text += "\nНавигация:"
        schedule_text += "\n• 'Календарь' - вернуться к выбору даты"
        schedule_text += "\n• 'Назад' - вернуться в главное меню"
        
        return schedule_text
    
    @staticmethod
    def get_subjects_list(subjects: List[dict]) -> str:
        """Форматирование списка дисциплин (для обратной совместимости)"""
        if not subjects:
            return "📚 На данный момент у вас нет активных дисциплин."
        
        subjects_text = f"📚 Ваши дисциплины ({len(subjects)}):\n\n"
        
        for i, subject in enumerate(subjects, 1):
            subjects_text += f"{i}. **{subject.get('title', 'Без названия')}**\n"
            
            if subject.get('abbreviation'):
                subjects_text += f"   *Сокращение: {subject['abbreviation']}*\n"
            
            if subject.get('description'):
                desc = subject['description']
                if len(desc) > 100:
                    desc = desc[:100] + "..."
                subjects_text += f"   {desc}\n"
            
            subjects_text += "\n"
        
        return subjects_text

    @staticmethod
    def get_subject_details(subject: dict) -> str:
        """Форматирование детальной информации о дисциплине"""
        subject_text = f"📚 **{subject.get('title', 'Без названия')}**\n\n"
        
        # Основная информация
        if subject.get('abbreviation'):
            subject_text += f"*Сокращение:* {subject['abbreviation']}\n"
        
        if subject.get('description'):
            subject_text += f"*Описание:* {subject['description']}\n"
        
        # Содержимое дисциплины (content)
        if subject.get('content'):
            content = subject['content']
            subject_text += f"\n*Содержание:*\n{content}\n"
        
        subject_text += "\n\n🔙 *Назад* - вернуться к списку дисциплин"
        
        return subject_text

    @staticmethod
    def get_assignments(subjects: List[dict]) -> str:
        """Форматирование заданий с содержимым дисциплин"""
        if not subjects:
            return "📚 На данный момент у вас нет активных дисциплин."
        
        assignments_text = f"📚 **Ваши дисциплины и задания** ({len(subjects)}):\n\n"
        
        for i, subject in enumerate(subjects, 1):
            assignments_text += f"**{i}. {subject.get('title', 'Без названия')}**\n"
            
            # Добавляем аббревиатуру если есть
            if subject.get('abbreviation'):
                assignments_text += f"*Сокращение:* {subject['abbreviation']}\n"
            
            # Добавляем содержимое дисциплины если есть
            if subject.get('content'):
                content = subject['content']
                # Ограничиваем длину для читаемости
                if len(content) > 250:
                    content = content[:250] + "..."
                assignments_text += f"*Содержание:* {content}\n"
            else:
                assignments_text += f"*Содержание:* Информация отсутствует\n"
            
            
            # Разделитель между дисциплинами
            assignments_text += "─" * 20 + "\n\n"
        
        assignments_text += "💡 *Для получения дополнительной информации используйте веб-интерфейс StudGram*\n\n"
        assignments_text += "🔄 *Обновить* - обновить список дисциплин\n"
        assignments_text += "🔙 *Назад* - вернуться в главное меню"
        
        return assignments_text

    @staticmethod
    def get_bot_info() -> str:
        """Информация о боте"""
        return """ℹ️ О боте StudGram

🤖 StudGram Bot - ваш умный помощник в учебе!

Основные возможности:

📚 Расписание занятий
• Просмотр расписания на любой день
• Удобный календарь для выбора даты
• Информация о времени и аудиториях

📝 Учебные задания
• Список всех дисциплин
• Детальная информация по каждому предмету
• Содержание учебных материалов

🤖 AI-ассистент
• Помощь с учебными вопросами
• Объяснение сложных тем
• Поддержка в выполнении заданий
• Работа с текстом и изображениями

👤 Личный профиль
• Ваши данные из системы StudGram
• Статус заявки и доступов
• Информация о группе и факультете

Техническая информация:
• Бот интегрирован с образовательной платформой StudGram
• Все данные синхронизируются в реальном времени
• Поддержка текстовых и голосовых сообщений

Для начала работы выберите нужный раздел в главном меню! 🚀

По всем вопросам обращайтесь к администрации вашего учебного заведения."""

    @staticmethod
    def get_profile(user: User) -> str:
        """Форматирование профиля пользователя"""
        status_text = "подтвержден" if user.status == UserStatus.APPROVED else "ожидает подтверждения"
        role_text = "Студент"
        
        profile_text = f"""👤 Ваш профиль:

📝 ФИО: {user.full_name}
🎓 Вуз: {user.university}"""
        
        if hasattr(user, 'faculty') and user.faculty:
            profile_text += f"\n📚 Факультет: {user.faculty}"
        
        profile_text += f"""
👥 Группа: {user.group}
🎯 Роль: {role_text}
✅ Статус регистрации: {status_text}"""

        if hasattr(user, 'system_id') and user.system_id:
            profile_text += f"\n🔗 ID в системе: {user.system_id}"

        # Добавляем информацию о статусе заявки
        if hasattr(user, 'application_approved'):
            application_status = "✅ подтверждена администратором" if user.application_approved else "⏳ на рассмотрении"
            profile_text += f"\n📋 Статус заявки: {application_status}"

        # Убрана ссылка на модератора
        if user.status == UserStatus.PENDING:
            profile_text += f"\n\n⏳ Ваш профиль отправлен на подтверждение администрации."
            profile_text += f"\n📨 Вы получите уведомление после проверки."

        return profile_text

    @staticmethod
    def get_registration_confirmation(reg_data: dict) -> str:
        """Подтверждение данных регистрации"""
        confirmation_text = f"""✅ Проверьте введенные данные:

📝 ФИО: {reg_data['full_name']}
🎓 ВУЗ: {reg_data['university']}"""
        
        # Добавляем факультет, если он есть
        if 'faculty' in reg_data:
            confirmation_text += f"\n📚 Факультет: {reg_data['faculty']}"
        
        confirmation_text += f"""
👥 Группа: {reg_data['group']}

Все данные верны?"""
        
        return confirmation_text

    @staticmethod
    def get_ai_welcome() -> str:
        """Приветственное сообщение AI-чата"""
        return """🤖 Чат-бот StudGram AI

Я здесь, чтобы помочь вам с учебными вопросами! Можете спросить меня о:
• Расписании занятий
• Домашних заданиях  
• Учебных материалах
• Подготовке к экзаменам
• И любых других учебных вопросах

Просто напишите ваш вопрос, и я постараюсь помочь!

Для выхода из режима чата отправьте /menu"""

    @staticmethod
    def get_ai_thinking() -> str:
        """Сообщение о процессе обработки AI"""
        return "⏳ AI-ассистент обрабатывает запрос..."

    @staticmethod
    def get_ai_response(response: str) -> str:
        """Форматирование ответа AI"""
        return f"🤖 AI-ассистент:\n\n{response}"

    @staticmethod
    def get_ai_error() -> str:
        """Сообщение об ошибке AI"""
        return "❌ Произошла ошибка при обращении к AI. Попробуйте позже."

    @staticmethod
    def get_empty_message() -> str:
        """Сообщение о пустом вводе"""
        return "🤖 AI-ассистент:\n\nВы отправили пустое сообщение. Пожалуйста, напишите ваш вопрос или запрос."

    @staticmethod
    def get_no_content_message() -> str:
        """Сообщение об отсутствии контента"""
        return "🤖 AI-ассистент:\n\nПожалуйста, отправьте текст или изображение для анализа."

    @staticmethod
    def get_chat_exit() -> str:
        """Сообщение о выходе из режима чата"""
        return """✅ Вы вышли из режима чат-бота. 

Чтобы продолжить общение, нажмите кнопку ниже или выберите 'Чат-бот' в меню."""

    # Убран метод get_management_info()

    @staticmethod
    def get_access_denied() -> str:
        """Сообщение об отказе в доступе"""
        return "❌ Доступ запрещен!"

    @staticmethod
    def get_not_approved() -> str:
        """Сообщение о неподтвержденном профиле"""
        return "❌ Ваш профиль еще не подтвержден. Доступ к этому разделу будет открыт после проверки."

    @staticmethod
    def get_error_message() -> str:
        """Общее сообщение об ошибке"""
        return "❌ Произошла ошибка. Попробуйте позже."

    @staticmethod
    def get_registration_start() -> str:
        """Начало регистрации"""
        return """Добро пожаловать в StudGram! 📚

Для регистрации укажите ваши данные.

Введите ваше ФИО:"""

    @staticmethod
    def get_registration_restart() -> str:
        """Перезапуск регистрации"""
        return "🔄 Начинаем регистрацию заново. Введите ваше ФИО:"

    @staticmethod
    def get_university_selection() -> str:
        """Выбор университета"""
        return "🎓 Выберите ваш вуз:"

    @staticmethod
    def get_faculty_selection(university: str) -> str:
        """Выбор факультета"""
        return f"🎓 Вуз: {university}\n📚 Выберите ваш факультет:"

    @staticmethod
    def get_group_selection(university: str, faculty: str = None) -> str:
        """Выбор группы"""
        faculty_text = f" (факультет: {faculty})" if faculty else ""
        return f"🎓 Вуз: {university}{faculty_text}\n👥 Выберите вашу группу:"

    @staticmethod
    def get_registration_complete(user: User, registration_success: bool = False) -> str:
        """Завершение регистрации"""
        faculty_text = f"\n📚 Факультет: {user.faculty}" if hasattr(user, 'faculty') and user.faculty else ""
        
        if user.status == UserStatus.APPROVED:
            status_text = f"✅ Регистрация завершена! Добро пожаловать в StudGram!{faculty_text}"
            # Убрано упоминание о модераторе
            if registration_success:
                status_text += "\n🔗 Ваш профиль синхронизирован с системой StudGram"
            else:
                status_text += "\n⚠️ Не удалось синхронизировать с системой StudGram"
        else:
            status_text = f"⏳ Ваш профиль отправлен на подтверждение администрации.{faculty_text}\nВы получите уведомление после проверки."
            if registration_success:
                status_text += "\n🔗 Ваш профиль синхронизирован с системой StudGram"
                
        return status_text
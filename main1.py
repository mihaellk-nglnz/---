import numpy as np
import pandas as pd
import io
import os
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)
import logging
import matplotlib.pyplot as plt
import sys
sys.setrecursionlimit(10000)
import telebot

TOKEN = "8535614557:AAGJjb-6zEhgjSiCCs69F8svjBMuhlrZVgQ"
bot = telebot.TeleBot(TOKEN)


logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)



class ReportBot:
    def __init__(self):
        self.user_data = {}

    def _get_user_id(self, update: Update) -> int:
        if update.callback_query:
            return update.callback_query.from_user.id
        return update.effective_user.id

    def _get_chat_id(self, update: Update) -> int:
        if update.callback_query:
            return update.callback_query.message.chat_id
        return update.message.chat_id

    async def _send_reply(self, update: Update, text: str, reply_markup=None):
        try:
            if update.callback_query:
                query = update.callback_query
                await query.answer()
                await query.edit_message_text(text, reply_markup=reply_markup)
            else:
                await update.message.reply_text(text, reply_markup=reply_markup)
        except Exception as e:
            logger.error(f"Ошибка отправки сообщения: {e}")

    def get_user_data(self, user_id: int) :
        if user_id not in self.user_data:
            self.user_data[user_id] = {
                'data': None,
                'filename': None,
                'file_type': None
            }
        return self.user_data[user_id]

    def _check_data_loaded(self, update: Update) -> bool:
        user_id = self._get_user_id(update)
        user_data = self._get_user_data(user_id)
        return user_data['data'] is not None

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):

        user = update.effective_user
        welcome_text = f"""
👋 Привет, {user.first_name}!

Я - бот для анализа данных и генерации отчетов.

📊 Что я умею:
• Анализировать CSV и Excel файлы
• Показывать статистику по данным
• Генерировать текстовые и Excel отчеты
• Создавать простые графики

📁 Как начать работу:
1. Отправьте мне CSV или Excel файл
2. Выберите нужную операцию из меню

Для помощи используйте команду /help
        """
        await update.message.reply_text(welcome_text)

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):


        help_text = """
📋 Доступные команды:
/start - Начало работы
/help - Эта справка
/stats - Статистика по загруженным данным
/report - Создать отчет
/clear - Очистить загруженные данные

📁 Поддерживаемые форматы:
• CSV файлы (.csv)
• Excel файлы (.xlsx, .xls)

⚙️ Как использовать:
1. Отправьте файл с данными
2. Используйте кнопки меню для анализа
3. Получите отчет в нужном формате
        """
        await update.message.reply_text(help_text)

    async def clear_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = self._get_user_id(update)
        self.user_data[user_id] = {'data': None, 'filename': None}
        await self._send_reply(update, "✅ Данные очищены.")

    async def handle_file(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        file = await update.message.document.get_file()
        user_id = update.effective_user.id
        user_data = self.get_user_data(user_id)

        file_bytes = await file.download_as_bytearray()

        file_name = update.message.document.file_name
        file_ext = os.path.splitext(file_name)[1].lower()

        try:

            if file_ext not in ['.csv', '.xlsx', '.xls']:
                await update.message.reply_text(
                    "❌ Неподдерживаемый формат файла. Отправьте CSV или Excel файл."
                )
                return

            if file_ext == '.csv':
                try:

                    try:
                        df = pd.read_csv(io.BytesIO(file_bytes), encoding='utf-8')
                    except:
                        df = pd.read_csv(io.BytesIO(file_bytes), encoding='cp1251')
                except Exception as e:
                    await update.message.reply_text(f"❌ Ошибка чтения CSV: {e}")
                    return
                file_type = 'csv'
            else:
                try:
                    df = pd.read_excel(io.BytesIO(file_bytes))
                except Exception as e:
                    await update.message.reply_text(f"❌ Ошибка чтения Excel: {e}")
                    return
                file_type = 'excel'
            user_data['data'] = df
            user_data['filename'] = file_name
            user_data['file_type'] = file_type

            info_text = f"""
✅ Файл успешно загружен!

📄 Информация о файле:
Название: {file_name}
Тип: {file_type.upper()}
Размер: {len(file_bytes)} байт
Записей: {len(df)} строк
Столбцов: {len(df.columns)}

📊 Доступные действия:
/stats - Посмотреть статистику
/report - Создать отчет
            """

            keyboard = [
                [
                    InlineKeyboardButton("📈 Статистика", callback_data="stats"),
                    InlineKeyboardButton("📊 Отчет", callback_data="report_menu")
                ],
                [
                    InlineKeyboardButton("📈 Графики", callback_data="charts_menu"),
                    InlineKeyboardButton("🧹 Очистить данные", callback_data="clear")
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await update.message.reply_text(info_text, reply_markup=reply_markup)

        except Exception as e:
            logger.error(f"Ошибка обработки файла: {e}")
            await update.message.reply_text(f"❌ Произошла ошибка: {e}")

    def _get_message_info(update):
        """Получить информацию о сообщении"""
        if update.callback_query:
            query = update.callback_query
            return {
                'user_id': query.from_user.id,
                'chat_id': query.message.chat_id,
                'message': query.message,
                'is_callback': True,
                'query': query
            }
        else:
            return {
                'user_id': update.effective_user.id,
                'chat_id': update.message.chat_id,
                'message': update.message,
                'is_callback': False,
                'query': None
            }

    async def show_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = self._get_user_id(update)
        user_data = self.get_user_data(user_id)
        if user_data['data'] is None:
            await self.send_reply(update, "❌ Нет загруженных данных. Отправьте файл сначала.")
            return

        df = user_data['data']
        if len(df) > 100 or len(df.columns) > 15:
            await self._send_stats_as_file(update, context, df, user_data['filename'])
            return

        try:
            part1 = f"""
    📊 СТАТИСТИКА ПО ДАННЫМ
    Файл: {user_data['filename']}
    
    📋 ОБЩАЯ ИНФОРМАЦИЯ:
    • Строк: {len(df)}
    • Столбцов: {len(df.columns)}
    • Заполненных ячеек: {df.count().sum()}
    • Пустых ячеек: {df.isnull().sum().sum()}
    """
            await self._send_reply(update, part1)

            numeric_cols = df.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                part2 = "📈 ЧИСЛОВЫЕ ДАННЫЕ:\n"
                for col in numeric_cols[:5]:
                    part2 += f"\n{col}:\n"
                    part2 += f"  • Среднее: {df[col].mean():.2f}\n"
                    part2 += f"  • Медиана: {df[col].median():.2f}\n"
                    part2 += f"  • Min/Max: {df[col].min():.2f}/{df[col].max():.2f}\n"
            else:
                part2 += "\nЧисловых столбцов не обнаружено\n"

            text_cols = df.select_dtypes(include=['object']).columns
            if len(text_cols) > 0:
                part3 = "📝 ТЕКСТОВЫЕ СТОЛБЦЫ:\n"
                for col in text_cols[:3]:
                    unique_count = df[col].nunique()
                    part3 += f"\n{col}:\n"
                    part3 += f"  • Уникальных значений: {unique_count}\n"
                    if unique_count <= 3:
                        top_values = df[col].value_counts().head(2)
                        for val, count in top_values.items():
                            percent = count / len(df) * 100
                            part3 += f"  • '{val}': {count} ({percent:.1f}%)\n"
            else:
                part3 += "\nТекстовых столбцов не обнаружено\n"

            keyboard = [
                [
                    InlineKeyboardButton("📊 Создать отчет", callback_data="report_menu"),
                    InlineKeyboardButton("📈 Графики", callback_data="charts_menu")
                ],
                [InlineKeyboardButton("🧹 Очистить", callback_data="clear")]
            ]

            reply_markup = InlineKeyboardMarkup(keyboard)

            await self._send_reply(update, context, part3, reply_markup = reply_markup)

        except Exception as e:
            logger.error(f"Ошибка: {e}")
            await self._send_reply(update, "⚠️ Статистика слишком большая для отображения. Создайте отчет для полной информации.")

    async def _send_stats_as_file(self, update: Update, context: ContextTypes.DEFAULT_TYPE,
                             df: pd.DataFrame, filename: str):
        try:
            stats_content = self._create_stats_file(df, filename)


            chat_id = self._get_chat_id(update)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_name = f"stats_{filename.split('.')[0]}_{timestamp}.txt"

            await context.bot.send_document(
                chat_id=chat_id,
                document=io.BytesIO(stats_content.encode('utf-8')),
                filename=file_name,
                caption=f"📊 Статистика по файлу: {filename}"
            )

            keyboard = [
                [InlineKeyboardButton("📊 Создать отчет", callback_data="report_menu"),
                 InlineKeyboardButton("📈 Графики", callback_data="charts_menu")],
                [InlineKeyboardButton("🧹 Очистить", callback_data="clear")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await self._send_reply(update, "📁 Статистика отправлена как файл.", reply_markup)

        except Exception as e:
            logger.error(f"Ошибка отправки файла: {e}")
            logger.error(f"Тип df: {type(df)}")
            logger.error(f"Колонки df: {df.columns.tolist() if hasattr(df, 'columns') else 'нет атрибута columns'}")

            await self._send_reply(update, f"❌ Ошибка: {str(e)[:100]}")

    def _create_stats_file(self, df, filename):
        content = f"""
    {'=' * 60}
    СТАТИСТИКА ПО ДАННЫМ
    {'=' * 60}
    Файл: {filename}
    Дата: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

    ОБЩАЯ ИНФОРМАЦИЯ:
    {'=' * 60}
    • Количество строк: {len(df)}
    • Количество столбцов: {len(df.columns)}
    • Заполненных ячеек: {df.count().sum()}
    • Пустых ячеек: {df.isnull().sum().sum()}

    ЧИСЛОВЫЕ СТОЛБЦЫ:
    {'=' * 60}
        """
        numeric_cols = df.select_dtypes(include=['number']).columns
        for col in numeric_cols:
            content += f"\n{col}:\n"
            content += f"  • Среднее: {df[col].mean():.2f}\n"
            content += f"  • Медиана: {df[col].median():.2f}\n"
            content += f"  • Min: {df[col].min():.2f}\n"
            content += f"  • Max: {df[col].max():.2f}\n"
            content += f"  • Станд. отклонение: {df[col].std():.2f}\n"
            content += f"  • Сумма: {df[col].sum():.2f}\n"

        content += f"\n\nТЕКСТОВЫЕ СТОЛБЦЫ:\n{'=' * 60}\n"

        text_cols = df.select_dtypes(include=['object']).columns
        for col in text_cols:
            unique_count = df[col].nunique()
            content += f"\n{col}:\n"
            content += f"  • Уникальных: {unique_count}\n"
            content += f"  • Заполнено: {df[col].count()}\n"
            content += f"  • Пропущено: {df[col].isnull.sum()}\n"
            if unique_count <= 10:
                top_values = df[col].value_counts().head(5)
                content += "  • Топ-5 значений:\n"
                for val, count in top_values.items():
                    percent = count / len(df) * 100
                    content += f"    '{val}': {count} ({percent:.1f}%)\n"

        return content

    async def report_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if update.callback_query:
            query = update.callback_query
            await query.answer()

        keyboard = [
            [
                InlineKeyboardButton("📄 Текстовый отчет (TXT)", callback_data="report_txt"),
                InlineKeyboardButton("📊 Excel отчет", callback_data="report_excel")
            ],
            [
                InlineKeyboardButton("📈 CSV выгрузка", callback_data="report_csv"),
                InlineKeyboardButton("◀️ Назад", callback_data="main_menu")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(
            "📋 Выберите формат отчета:",
            reply_markup=reply_markup
        )

    async def generate_report(self, update: Update, context: ContextTypes.DEFAULT_TYPE, report_type: str):
        query = update.callback_query
        await query.answer()

        user_id = update.effective_user.id
        user_data = self.get_user_data(user_id)

        if user_data['data'] is None:
            await query.edit_message_text("❌ Нет загруженных данных.")
            return

        df = user_data['data']
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = user_data['filename'].split('.')[0]

        try:
            if report_type == 'txt':
                report_content = self._generate_text_report(df, user_data['filename'])
                await context.bot.send_document(
                    chat_id=query.message.chat_id,
                    document=io.BytesIO(report_content.encode('utf-8')),
                    filename=f"report_{filename}_{timestamp}.txt",
                    caption="📄 Текстовый отчет готов!"
                )

            elif report_type == 'excel':

                excel_buffer = self._generate_excel_report(df, user_data['filename'])

                await context.bot.send_document(
                    chat_id=query.message.chat_id,
                    document=io.BytesIO(excel_buffer.getvalue()),
                    filename=f"report_{filename}_{timestamp}.xlsx",
                    caption="📊 Excel отчет готов!"
                )


            await self.show_main_menu(update, context)

        except Exception as e:
            logger.error(f"Ошибка генерации отчета: {e}")
            await query.edit_message_text(f"❌ Ошибка при создании отчета: {e}")

    def _generate_text_report(self, df, filename):

        report = f"""
{'=' * 60}
📊 ОТЧЕТ ПО ДАННЫМ
{'=' * 60}
Файл: {filename}
Дата генерации: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Всего записей: {len(df)}
Всего столбцов: {len(df.columns)}
{'=' * 60}

1. ОБЩАЯ ИНФОРМАЦИЯ:
{'-' * 40}
{df.info()}

2. СТАТИСТИКА:
{'-' * 40}
{df.describe().to_string()}

3. ПРОПУЩЕННЫЕ ЗНАЧЕНИЯ:
{'-' * 40}
"""
        for col in df.columns:
            missing = df[col].isnull().sum()
            if missing > 0:
                report += f"{col}: {missing} пропущенных ({missing / len(df) * 100:.1f}%)\n"

        report += "\n4. ПЕРВЫЕ 10 ЗАПИСЕЙ:\n"
        report += "-" * 40 + "\n"
        report += df.head(10).to_string()

        return report

    def _generate_excel_report(self, df, filename):

        output = io.BytesIO()

        with pd.ExcelWriter(output, engine='openpyxl') as writer:

            df.to_excel(writer, sheet_name='Данные', index=False)

            stats_data = []
            for col in df.columns:
                if pd.api.types.is_numeric_dtype(df[col]):
                    stats_data.append({
                        'Столбец': col,
                        'Тип': str(df[col].dtype),
                        'Записей': len(df[col]),
                        'Заполнено': df[col].count(),
                        'Пропущено': df[col].isnull().sum(),
                        'Среднее': df[col].mean(),
                        'Медиана': df[col].median(),
                        'Минимум': df[col].min(),
                        'Максимум': df[col].max(),
                        'Стандартное отклонение': df[col].std()
                    })
                else:
                    stats_data.append({
                        'Столбец': col,
                        'Тип': str(df[col].dtype),
                        'Записей': len(df[col]),
                        'Заполнено': df[col].count(),
                        'Пропущено': df[col].isnull().sum(),
                        'Уникальных': df[col].nunique(),
                        'Наиболее частые': df[col].mode().iloc[0] if not df[col].mode().empty else 'N/A'
                    })

            stats_df = pd.DataFrame(stats_data)
            stats_df.to_excel(writer, sheet_name='Статистика', index=False)

            if df.select_dtypes(include=['number']).shape[1] > 0:
                desc_stats = df.describe()
                desc_stats.to_excel(writer, sheet_name='Описательная статистика')

            for sheet_name in writer.sheets:
                worksheet = writer.sheets[sheet_name]
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width

        output.seek(0)
        return output

    async def charts_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):

        query = update.callback_query
        await query.answer()

        user_id = update.effective_user.id
        user_data = self.get_user_data(user_id)

        if user_data['data'] is None:
            await query.edit_message_text("❌ Нет загруженных данных.")
            return

        df = user_data['data']
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()

        if not numeric_cols:
            await query.edit_message_text("❌ Нет числовых данных для построения графиков.")
            return

        keyboard = []

        for col in numeric_cols[:8]:
            keyboard.append([InlineKeyboardButton(f"📊 Гистограмма: {col}", callback_data=f"hist_{col}")])

        if len(numeric_cols) >= 2:
            keyboard.append([InlineKeyboardButton("📈 Все гистограммы", callback_data="hist_all")])
            keyboard.append([InlineKeyboardButton("🔗 Диаграмма рассеяния", callback_data="scatter_menu")])

        keyboard.append([InlineKeyboardButton("◀️ Назад", callback_data="main_menu")])

        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(
            "📈 Выберите тип графика:",
            reply_markup=reply_markup
        )

    async def generate_chart(self, update: Update, context: ContextTypes.DEFAULT_TYPE):

        query = update.callback_query
        await query.answer()

        user_id = update.effective_user.id
        user_data = self.get_user_data(user_id)

        if user_data['data'] is None:
            await query.edit_message_text("❌ Нет загруженных данных.")
            return

        df = user_data['data']
        callback_data = query.data

        try:
            if callback_data.startswith('hist_'):
                col_name = callback_data[5:]
                parts = callback_data.split('_')
                if len(parts) < 2:
                    await query.edit_message_text("❌ Ошибка в данных для графика.")
                    return

                if col_name == 'all':
                    numeric_cols = df.select_dtypes(include=['number']).columns
                    if len(numeric_cols) == 0:
                        await query.edit_message_text("❌ Нет числовых столбцов для графиков.")
                        return

                    n_cols = min(4, len(numeric_cols))
                    n_rows = (len(numeric_cols) + n_cols - 1) // n_cols

                    fig, axes = plt.subplots(n_rows, n_cols, figsize=(4 * n_cols, 3 * n_rows))
                    if n_rows == 1 and n_cols == 1:
                        axes = [axes]
                    elif n_rows == 1 or n_cols == 1:
                        axes = axes.flatten()
                    else:
                        axes = axes.flatten()

                    for i, col in enumerate(numeric_cols):
                        if i < len(axes):
                            ax = axes[i]
                            df[col].hist(ax=ax, bins=20, edgecolor='black', color='skyblue')
                            ax.set_title(f'{col[:15]}...' if len(col) > 15 else col, fontsize=10)
                            ax.set_xlabel('')
                            ax.set_ylabel('Частота')
                            ax.tick_params(axis='x', rotation=45)

                    for i in range(len(numeric_cols), len(axes)):
                        axes[i].set_visible(False)

                    plt.tight_layout()
                    caption = f"📊 Гистограммы всех числовых столбцов\nВсего: {len(numeric_cols)}"

                else:
                    if col_name not in df.columns:
                        await query.edit_message_text(f"❌ Столбец '{col_name}' не найден.")
                        return

                    if not pd.api.types.is_numeric_dtype(df[col_name]):
                        await query.edit_message_text(f"❌ Столбец '{col_name}' не является числовым.")
                        return

                    plt.figure(figsize=(10, 6))
                    df[col_name].hist(bins=20, edgecolor='black', color='skyblue')
                    plt.title(f'Гистограмма: {col_name}')
                    plt.xlabel(col_name)
                    plt.ylabel('Частота')
                    plt.grid(True, alpha=0.3)
                    caption = f"📊 Гистограмма столбца: {col_name}"

                buffer = io.BytesIO()
                plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
                buffer.seek(0)
                plt.close()

                await context.bot.send_photo(
                    chat_id=query.message.chat_id,
                    photo=buffer,
                    caption=caption
                )

            elif callback_data == 'scatter_menu':
                await self.show_scatter_menu(update, context)
                return

        except Exception as e:
            logger.error(f"Ошибка генерации графика: {e}")
            await query.edit_message_text(f"❌ Ошибка при создании графика: {e}")

    async def show_scatter_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):

        query = update.callback_query
        await query.answer()

        user_id = update.effective_user.id
        user_data = self.get_user_data(user_id)
        df = user_data['data']
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()

        if len(numeric_cols) < 2:
            await query.edit_message_text("❌ Нужно минимум 2 числовых столбца для диаграммы рассеяния.")
            return

        keyboard = []

        pairs = []
        for i, x_col in enumerate(numeric_cols[:4]):
            for j, y_col in enumerate(numeric_cols[:4]):
                if i != j and (y_col, x_col) not in pairs:
                    pairs.append((x_col, y_col))
                    keyboard.append([
                        InlineKeyboardButton(
                            f"{x_col[:10]} vs {y_col[:10]}",
                            callback_data=f"scatter_{x_col}_{y_col}"
                        )
                    ])

        keyboard.append([InlineKeyboardButton("◀️ Назад", callback_data="charts_menu")])

        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(
            "🔗 Выберите столбцы для диаграммы рассеяния:",
            reply_markup=reply_markup
        )

    async def generate_scatter(self, update: Update, context: ContextTypes.DEFAULT_TYPE):

        query = update.callback_query
        await query.answer()

        user_id = update.effective_user.id
        user_data = self.get_user_data(user_id)
        df = user_data['data']

        parts = query.data.split(',')
        if len(parts) != 3:
            await query.edit_message_text("❌ Ошибка в данных для графика. Недостаточно переменных для создания диаграммы")
            return

        _, x_col, y_col = parts

        try:
            if x_col not in df.columns or y_col not in df.columns:
                await query.edit_message_text(f"❌ Один из столбцов не найден: {x_col}, {y_col}")
                return

            if not pd.api.types.is_numeric_dtype(df[x_col]) or not pd.api.types.is_numeric_dtype(df[y_col]):
                await query.edit_message_text(f"❌ Столбцы должны быть числовыми.")
                return

            clean_df = df[[x_col, y_col]].dropna()

            if len(clean_df) == 0:
                await query.edit_message_text(f"❌ Нет данных для построения графика.")
                return

            plt.figure(figsize=(10, 6))
            plt.scatter(clean_df[x_col], clean_df[y_col], alpha=0.6, edgecolors='w', s=100)
            plt.title(f'Диаграмма рассеяния: {x_col} vs {y_col}')
            plt.xlabel(x_col)
            plt.ylabel(y_col)
            plt.grid(True, alpha=0.3)

            if len(clean_df) >= 2:
                try:
                    z = np.polyfit(clean_df[x_col], clean_df[y_col], 1)
                    p = np.poly1d(z)
                    x_range = np.linspace(clean_df[x_col].min(), clean_df[x_col].max(), 100)
                    plt.plot(x_range, p(x_range), "r--", alpha=0.8, label='Линия тренда')
                    plt.legend()
                except Exception as e:
                    logger.warning(f"Не удалось построить линию тренда: {e}")

            buffer = io.BytesIO()
            plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
            buffer.seek(0)
            plt.close()

            await context.bot.send_photo(
                chat_id=query.message.chat_id,
                photo=buffer,
                caption=f"🔗 Диаграмма рассеяния\nX: {x_col}\nY: {y_col}\nТочек: {len(clean_df)}"
            )

        except Exception as e:
            logger.error(f"Ошибка генерации scatter: {e}")
            await query.edit_message_text(f"❌ Ошибка: {e}")

    async def clear_data(self, update: Update, context: ContextTypes.DEFAULT_TYPE):

        query = update.callback_query
        await query.answer()

        user_id = update.effective_user.id
        if user_id in self.user_data:
            self.user_data[user_id] = {
                'data': None,
                'filename': None,
                'file_type': None
            }

        await query.edit_message_text(
            "✅ Данные очищены. Вы можете загрузить новый файл."
        )

    async def show_main_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):

        keyboard = [
            [
                InlineKeyboardButton("📈 Статистика", callback_data="stats"),
                InlineKeyboardButton("📊 Отчет", callback_data="report_menu")
            ],
            [
                InlineKeyboardButton("📈 Графики", callback_data="charts_menu"),
                InlineKeyboardButton("🧹 Очистить", callback_data="clear")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.callback_query.edit_message_text(
            "📁 Главное меню. Выберите действие:",
            reply_markup=reply_markup
        )

    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):

        query = update.callback_query
        await query.answer()

        callback_data = query.data

        if callback_data == "stats":
            await self.show_stats(update, context)
        elif callback_data == "report_menu":
            await self.report_menu(update, context)
        elif callback_data == "charts_menu":
            await self.charts_menu(update, context)
        elif callback_data.startswith("report_"):
            report_type = callback_data[7:]
            await self.generate_report(update, context, report_type)
        elif callback_data.startswith("hist_"):
            await self.generate_chart(update, context)
        elif callback_data.startswith("scatter_"):
            await self.generate_scatter(update, context)
        elif callback_data == "scatter_menu":
            await self.show_scatter_menu(update, context)
        elif callback_data == "clear":
            await self.clear_data(update, context)
        elif callback_data == "main_menu":
            await self.show_main_menu(update, context)



def main():

    report_bot = ReportBot()

    application = Application.builder().token(TOKEN).build()
    application.add_handler(CommandHandler("start", report_bot.start))
    application.add_handler(CommandHandler("help", report_bot.help_command))
    application.add_handler(CommandHandler("stats", report_bot.show_stats))
    application.add_handler(CommandHandler("report", report_bot.report_menu))
    application.add_handler(CommandHandler("clear", report_bot.clear_data))
    application.add_handler(MessageHandler(
        filters.Document.ALL,
        report_bot.handle_file
    ))

    application.add_handler(CallbackQueryHandler(report_bot.handle_callback))

    print("🤖 Бот запущен...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()


"""Модуль для работы с базой данных"""
import contextlib
import logging
from datetime import datetime
from typing import Optional, List, Tuple

from mysql.connector import connect, Error, MySQLConnection
from settings import password, database_name

logger = logging.getLogger(__name__)


@contextlib.contextmanager
def create_connection() -> MySQLConnection:
    """Контекстный менеджер для подключения к БД"""
    connection = None
    try:
        connection = connect(
            host="localhost",
            user="root",
            passwd=password,
            db=database_name,
            charset='utf8mb4',
            connect_timeout=10
        )
        logger.info("✅ Connection to MySQL DB successful")
        yield connection
        connection.commit()
    except Error as err:
        logger.error(f"❌ MySQL error: {err}")
        if connection:
            connection.rollback()
        raise
    finally:
        if connection and connection.is_connected():
            connection.close()
            logger.info("🔌 MySQL connection closed")


def get_holidays() -> Optional[List[Tuple[str, str]]]:
    """Получить праздники/события на текущую дату"""
    try:
        with create_connection() as connection:
            cursor = connection.cursor()
            current_date = datetime.now().strftime('%m-%d')

            query = "SELECT FIO, event FROM holidays WHERE holly_date = %s"
            cursor.execute(query, (current_date,))

            result = cursor.fetchall()
            cursor.close()
            return result if result else None

    except Error as e:
        logger.error(f"Error fetching holidays: {e}")
        return None


# from mysql.connector import connect, Error  #
# from settings import password, database_name  #
# from datetime import datetime
# import contextlib


# @contextlib.contextmanager
# def create_connection():
#     connection = None
#     try:
#         connection = connect(
#             host="localhost",
#             user="root",
#             passwd=password,
#             db=database_name,
#         )
#         print("Connection to MySQL DB successful")
#         yield connection
#     except Error as err:
#         print(f"The error '{err}' occurred")
#         if connection:
#             connection.rollback()
#         raise
#     finally:
#         if connection and connection.is_connected():
#             connection.close()
#             print("MySQL connection closed")
#
# def get_holidays():
#     with create_connection() as connection:
#         if not connection:
#             return None
#         cursor = connection.cursor()
#         # Определение текущей даты
#         current_date = datetime.now().strftime('%m-%d')
#         # метод strftime(), который позволяет форматировать дату по заданной маске.
#         # current_date = datetime.date.today().isoformat()
#         # # isoformat() - перевод datetime.date в str
#         # Выполняем операции с базой данных
#         # Безопасное выполнение запроса через параметры
#         query_hollydays = "SELECT FIO, event FROM holidays WHERE holly_date = %s"
#         # %s — это плейсхолдер (placeholder), который обозначает место, куда будет безопасно подставлено
#         # значение.
#         cursor.execute(query_hollydays, (current_date,))
#         result = cursor.fetchall()
#         # Соединение автоматически закроется после выхода из блока with
#     return result

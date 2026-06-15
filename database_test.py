import psycopg2

def create_db(conn):
    """Создает структуру БД (таблицы)."""
    with conn.cursor() as cur:
        # Удаление старых таблиц добавлено для удобства многократного тестирования скрипта
        cur.execute("DROP TABLE IF EXISTS phones;")
        cur.execute("DROP TABLE IF EXISTS clients;")
        
        cur.execute("""
            CREATE TABLE IF NOT EXISTS clients (
                id SERIAL PRIMARY KEY,
                first_name VARCHAR(50) NOT NULL,
                last_name VARCHAR(50) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL
            );
        """)
        
        cur.execute("""
            CREATE TABLE IF NOT EXISTS phones (
                id SERIAL PRIMARY KEY,
                client_id INTEGER REFERENCES clients(id) ON DELETE CASCADE,
                phone VARCHAR(20) NOT NULL
            );
        """)
    conn.commit()


def add_client(conn, first_name, last_name, email, phones=None):
    """Добавляет нового клиента и возвращает его ID."""
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO clients(first_name, last_name, email)
            VALUES (%s, %s, %s) RETURNING id;
        """, (first_name, last_name, email))
        
        client_id = cur.fetchone()[0]

        if phones:
            if isinstance(phones, str):
                phones = [phones]
            for phone in phones:
                cur.execute("""
                    INSERT INTO phones(client_id, phone)
                    VALUES (%s, %s);
                """, (client_id, phone))
    conn.commit()
    return client_id


def add_phone(conn, client_id, phone):
    """Добавляет телефон для существующего клиента."""
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO phones(client_id, phone)
            VALUES (%s, %s);
        """, (client_id, phone))
    conn.commit()


def change_client(conn, client_id, first_name=None, last_name=None, email=None, phones=None):
    """Изменяет данные о клиенте."""
    with conn.cursor() as cur:
        if first_name:
            cur.execute("UPDATE clients SET first_name=%s WHERE id=%s", (first_name, client_id))
        if last_name:
            cur.execute("UPDATE clients SET last_name=%s WHERE id=%s", (last_name, client_id))
        if email:
            cur.execute("UPDATE clients SET email=%s WHERE id=%s", (email, client_id))
            
        # Если передан новый список телефонов, заменяем старые номера новыми
        if phones is not None:
            cur.execute("DELETE FROM phones WHERE client_id=%s", (client_id,))
            if isinstance(phones, str):
                phones = [phones]
            for phone in phones:
                cur.execute("INSERT INTO phones(client_id, phone) VALUES (%s, %s)", (client_id, phone))
    conn.commit()


def delete_phone(conn, client_id, phone):
    """Удаляет телефон для существующего клиента."""
    with conn.cursor() as cur:
        cur.execute("DELETE FROM phones WHERE client_id=%s AND phone=%s", (client_id, phone))
    conn.commit()


def delete_client(conn, client_id):
    """Удаляет существующего клиента (телефоны удаляются каскадно)."""
    with conn.cursor() as cur:
        cur.execute("DELETE FROM clients WHERE id=%s", (client_id,))
    conn.commit()


def find_client(conn, first_name=None, last_name=None, email=None, phone=None):
    """Найти клиента по его данным: имени, фамилии, email или телефону."""
    with conn.cursor() as cur:
        query = """
            SELECT c.id, c.first_name, c.last_name, c.email, p.phone
            FROM clients c
            LEFT JOIN phones p ON c.id = p.client_id
            WHERE 1=1
        """
        params = []
        
        if first_name:
            query += " AND c.first_name=%s"
            params.append(first_name)
        if last_name:
            query += " AND c.last_name=%s"
            params.append(last_name)
        if email:
            query += " AND c.email=%s"
            params.append(email)
        if phone:
            query += " AND p.phone=%s"
            params.append(phone)

        cur.execute(query, tuple(params))
        return cur.fetchall()


# --- Демонстрация работы функций ---
if __name__ == '__main__':
    # Укажите актуальные данные для подключения к вашей БД PostgreSQL
    DB_NAME = "clients_db"
    DB_USER = "postgres"
    DB_PASS = "123" # Замените на ваш пароль

    try:
        with psycopg2.connect(database=DB_NAME, user=DB_USER, password=DB_PASS) as conn:
            print("1. Создание структуры БД...")
            create_db(conn)

            print("2. Добавление клиентов...")
            client1_id = add_client(conn, "Иван", "Иванов", "ivan@example.com", phones=["+79991234567", "+79997654321"])
            client2_id = add_client(conn, "Петр", "Петров", "petr@example.com") # Без телефона
            print(f"Добавлены клиенты с ID: {client1_id}, {client2_id}")

            print("3. Добавление телефона существующему клиенту...")
            add_phone(conn, client2_id, "+78005553535")

            print("4. Изменение данных клиента (Смена фамилии и email Петра)...")
            change_client(conn, client2_id, last_name="Сидоров", email="sidorov@example.com")

            print("5. Поиск клиента по имени и фамилии ('Иван Иванов')...")
            found = find_client(conn, first_name="Иван", last_name="Иванов")
            print("Результат поиска:", found)

            print("6. Поиск клиента по номеру телефона ('+78005553535')...")
            found_by_phone = find_client(conn, phone="+78005553535")
            print("Результат поиска:", found_by_phone)

            print("7. Удаление конкретного телефона у Ивана...")
            delete_phone(conn, client1_id, "+79991234567")

            print("8. Удаление клиента (Ивана)...")
            delete_client(conn, client1_id)
            
            print("Проверка, что Иван и его оставшиеся телефоны удалены:")
            print(find_client(conn, first_name="Иван"))

    except psycopg2.OperationalError as e:
        print(f"Ошибка подключения к БД. Убедитесь, что БД '{DB_NAME}' существует и пароль верен.\nДетали: {e}")
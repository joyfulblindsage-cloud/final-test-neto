import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

# ==========================================
# 1. ЗАГРУЗКА И ПОДГОТОВКА ДАННЫХ
# ==========================================
@st.cache_data
def load_data():
    # Загружаем три CSV-файла
    # Убедитесь, что файлы лежат в той же папке, что и скрипт
    users = pd.read_csv('users.csv')
    items = pd.read_csv('items.csv')
    orders = pd.read_csv('orders.csv')
    
    # 3. Объединение таблиц
    df = orders.merge(users, on='user_id', how='left').merge(items, on='item_id', how='left')
    
    # 4. Очистка данных
    # Проверка пропусков (для самопроверки можно раскомментировать print)
    # print(df.isnull().sum())
    df.fillna('Unknown', inplace=True)
    
    # Приведение типов данных
    df['order_date'] = pd.to_datetime(df['order_date'])
    df['registration_date'] = pd.to_datetime(df['registration_date'])
    
    # Расчёт выручки за позицию (quantity * price_per_unit)
    df['total_price'] = df['quantity'] * df['price_per_unit']
    
    # Извлечение дня недели для дальнейшего анализа
    df['day_of_week'] = df['order_date'].dt.day_name()
    
    return df

# ==========================================
# 2. НАСТРОЙКА ИНТЕРФЕЙСА И ФИЛЬТРОВ
# ==========================================
st.title(" Аналитический дашборд интернет-магазина")
st.markdown("Дашборд для отдела маркетинга и менеджмента на основе данных за последний месяц.")
st.markdown("---")

# Загрузка данных
df = load_data()

# Боковая панель с фильтрами (влияет на все вкладки)
st.sidebar.header(" Фильтры")

min_date = df['order_date'].min().date()
max_date = df['order_date'].max().date()

selected_dates = st.sidebar.slider(
    "Диапазон дат заказов",
    min_value=min_date,
    max_value=max_date,
    value=(min_date, max_date)
)

categories = ['Все'] + sorted(df['category'].unique().tolist())
selected_category = st.sidebar.selectbox("Категория товара", categories)

# Применение фильтров к DataFrame
mask = (df['order_date'].dt.date >= selected_dates[0]) & (df['order_date'].dt.date <= selected_dates[1])
if selected_category != 'Все':
    mask &= (df['category'] == selected_category)
    
filtered_df = df[mask].copy()

# Предварительные расчёты метрик и агрегаций (чтобы они были доступны на всех вкладках)
total_orders = len(filtered_df)
total_revenue = filtered_df['total_price'].sum()
unique_users = filtered_df['user_id'].nunique()
avg_check = total_revenue / total_orders if total_orders > 0 else 0

if not filtered_df.empty:
    top_items = filtered_df.groupby('item_name')['total_price'].sum().sort_values(ascending=True).tail(10)
    cat_revenue = filtered_df.groupby('category')['total_price'].sum()
    
    # Маппинг дней недели на русский язык и сортировка
    day_map = {
        'Monday': 'Понедельник', 'Tuesday': 'Вторник', 'Wednesday': 'Среда',
        'Thursday': 'Четверг', 'Friday': 'Пятница', 'Saturday': 'Суббота', 'Sunday': 'Воскресенье'
    }
    filtered_df['day_of_week_ru'] = filtered_df['day_of_week'].map(day_map)
    orders_by_day = filtered_df.groupby('day_of_week_ru').size().reindex(list(day_map.values())).fillna(0)
    
    # Переменные для аналитических выводов
    top_category = cat_revenue.idxmax()
    top_category_pct = (cat_revenue.max() / cat_revenue.sum()) * 100
    top_item = top_items.idxmax()
    peak_day = orders_by_day.idxmax()

# Создание вкладок
tab1, tab2, tab3, tab4 = st.tabs([" Сырые данные", " Ключевые показатели", " Визуализация", " Аналитические выводы"])

# ==========================================
# ВКЛАДКА 1: СЫРЫЕ ДАННЫЕ
# ==========================================
with tab1:
    st.header("Сырые данные")
    st.write(f"Отображается **{len(filtered_df)}** записей из {len(df)} с учётом выбранных фильтров.")
    st.dataframe(filtered_df)

# ==========================================
# ВКЛАДКА 2: КЛЮЧЕВЫЕ ПОКАЗАТЕЛИ
# ==========================================
with tab2:
    st.header("Ключевые показатели (KPI)")
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Общее кол-во заказов", f"{total_orders}")
    col2.metric("Общая выручка", f"{total_revenue:,.2f} ₽")
    col3.metric("Уник. пользователей", f"{unique_users}")
    col4.metric("Средний чек", f"{avg_check:,.2f} ₽")

# ==========================================
# ВКЛАДКА 3: ВИЗУАЛИЗАЦИЯ
# ==========================================
with tab3:
    st.header("Визуализация данных")
    
    if not filtered_df.empty:
        # 1. Топ-10 товаров по выручке
        st.subheader("Топ-10 товаров по выручке")
        fig1, ax1 = plt.subplots(figsize=(10, 6))
        ax1.barh(top_items.index, top_items.values, color='skyblue')
        ax1.set_xlabel("Выручка (руб.)")
        ax1.set_title("Распределение выручки по топ-10 товарам")
        plt.tight_layout()
        st.pyplot(fig1)
        
        # 2. Выручка по категориям
        st.subheader("Доля категорий в общей выручке")
        fig2, ax2 = plt.subplots(figsize=(8, 8))
        ax2.pie(cat_revenue, labels=cat_revenue.index, autopct='%1.1f%%', startangle=140, colors=plt.cm.Paired.colors)
        ax2.axis('equal')  # Равное соотношение сторон для правильного круга
        st.pyplot(fig2)
        
        # 3. Зависимость количества заказов от дня недели
        st.subheader("Активность заказов по дням недели")
        fig3, ax3 = plt.subplots(figsize=(10, 5))
        ax3.plot(orders_by_day.index, orders_by_day.values, marker='o', linestyle='-', color='green', linewidth=2)
        ax3.set_xlabel("День недели")
        ax3.set_ylabel("Количество заказов")
        ax3.set_title("Динамика количества заказов")
        plt.xticks(rotation=45)
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.tight_layout()
        st.pyplot(fig3)
    else:
        st.warning("Нет данных для отображения графиков. Попробуйте изменить параметры фильтрации.")

# ==========================================
# ВКЛАДКА 4: АНАЛИТИЧЕСКИЕ ВЫВОДЫ
# ==========================================
with tab4:
    st.header("Аналитический отчёт для руководства")
    
    if not filtered_df.empty:
        st.markdown(f"""
        ### Краткие выводы по бизнесу:
        
        *  **Локомотив продаж:** Основная выручка приходится на категорию **«{top_category}»** (составляет **{top_category_pct:.1f}%** от общего оборота).
        *  **Хит продаж:** Товар **«{top_item}»** является абсолютным лидером по генерации выручки. Рекомендуется поддерживать его неснижаемый остаток на складе.
        *  **Пиковая нагрузка:** Наибольшее количество заказов пользователи оформляют в **{peak_day}**. В этот день необходимо обеспечивать максимальную пропускную способность логистики и службы поддержки.
        *  **Потенциал корзины:** Текущий средний чек составляет **{avg_check:,.2f} ₽**. Маркетинговому отделу рекомендуется запустить акцию «Бесплатная доставка от {int(avg_check * 1.2)} ₽», чтобы стимулировать пользователей добавлять больше товаров в корзину.
        """)
    else:
        st.info("Выберите другие параметры фильтрации для формирования текстовых выводов.")
from flask import Flask, render_template, abort, request
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Используем non-interactive backend
import matplotlib.pyplot as plt
import os
import sys
import math

app = Flask(__name__)

# Настройка стиля для графиков
try:
    import seaborn as sns
    sns.set_style("whitegrid")
except ImportError:
    pass  # seaborn не обязателен

plt.rcParams['figure.figsize'] = (12, 6)
plt.rcParams['font.size'] = 10

# Получаем абсолютный путь к директории проекта
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "global_air_pollution_dataset.csv")
STATIC_DIR = os.path.join(BASE_DIR, "static")

# Создаем директорию static если её нет
if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR)

# Загружаем данные
try:
    df = pd.read_csv(DATA_PATH)
    # Исправляем пробелы в названиях колонок
    df.columns = df.columns.str.replace(" ", "_")
    
    # Конвертируем числовые колонки в правильные типы
    numeric_columns = ['AQI_Value', 'CO_AQI_Value', 'Ozone_AQI_Value', 'NO2_AQI_Value', 'PM2.5_AQI_Value']
    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Удаляем строки с NaN в критических колонках
    df = df.dropna(subset=['AQI_Value', 'City', 'Country'])
    
    print(f"✓ Данные загружены успешно: {len(df)} записей")
except Exception as e:
    print(f"✗ Ошибка загрузки данных: {e}")
    sys.exit(1)

# Функции создания графиков для главной страницы
def create_analytics_charts():
    try:
        # 1. График топ-10 загрязненных городов
        df_sorted = df.copy()
        df_sorted["AQI_Value"] = pd.to_numeric(df_sorted["AQI_Value"], errors='coerce')
        df_sorted = df_sorted.dropna(subset=['AQI_Value', 'City'])
        top = df_sorted.sort_values(by="AQI_Value", ascending=False).head(10)
        plt.figure(figsize=(14, 6))
        plt.barh(top["City"].astype(str), top["AQI_Value"].astype(float), color='#e74c3c')
        plt.xlabel("AQI Value", fontsize=12, fontweight='bold')
        plt.ylabel("City", fontsize=12, fontweight='bold')
        plt.title("Top 10 Most Polluted Cities by AQI Value", fontsize=14, fontweight='bold')
        plt.tight_layout()
        plt.savefig(os.path.join(STATIC_DIR, "aqi_chart.png"), dpi=100, bbox_inches='tight')
        plt.close()
        
        # 2. Распределение по категориям AQI
        category_counts = df["AQI_Category"].value_counts()
        plt.figure(figsize=(10, 6))
        colors = ['#2ecc71', '#f39c12', '#e67e22', '#e74c3c', '#8e44ad', '#34495e']
        plt.pie(category_counts.values, labels=category_counts.index, autopct='%1.1f%%', 
                startangle=90, colors=colors[:len(category_counts)])
        plt.title("Distribution of AQI Categories", fontsize=14, fontweight='bold')
        plt.axis('equal')
        plt.tight_layout()
        plt.savefig(os.path.join(STATIC_DIR, "category_distribution.png"), dpi=100, bbox_inches='tight')
        plt.close()
        
        # 3. Топ-10 стран по среднему AQI
        df_country = df.copy()
        df_country["AQI_Value"] = pd.to_numeric(df_country["AQI_Value"], errors='coerce')
        df_country = df_country.dropna(subset=['AQI_Value', 'Country'])
        country_avg = df_country.groupby("Country")["AQI_Value"].mean().sort_values(ascending=False).head(10)
        plt.figure(figsize=(12, 6))
        plt.barh(country_avg.index.astype(str), country_avg.values.astype(float), color='#3498db')
        plt.xlabel("Average AQI Value", fontsize=12, fontweight='bold')
        plt.ylabel("Country", fontsize=12, fontweight='bold')
        plt.title("Top 10 Countries by Average AQI", fontsize=14, fontweight='bold')
        plt.tight_layout()
        plt.savefig(os.path.join(STATIC_DIR, "country_avg_aqi.png"), dpi=100, bbox_inches='tight')
        plt.close()
        
        # 4. Сравнение средних значений загрязнителей
        pollutants = ['CO_AQI_Value', 'Ozone_AQI_Value', 'NO2_AQI_Value', 'PM2.5_AQI_Value']
        avg_values = [pd.to_numeric(df[p], errors='coerce').mean() for p in pollutants]
        labels = ['CO', 'Ozone', 'NO2', 'PM2.5']
        
        plt.figure(figsize=(10, 6))
        bars = plt.bar(labels, avg_values, color=['#e74c3c', '#3498db', '#2ecc71', '#f39c12'])
        plt.ylabel("Average AQI Value", fontsize=12, fontweight='bold')
        plt.title("Average Pollutant Levels", fontsize=14, fontweight='bold')
        plt.grid(axis='y', alpha=0.3)
        
        # Добавляем значения на столбцы
        for bar, value in zip(bars, avg_values):
            plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                    f'{value:.1f}', ha='center', va='bottom', fontweight='bold')
        
        plt.tight_layout()
        plt.savefig(os.path.join(STATIC_DIR, "pollutants_comparison.png"), dpi=100, bbox_inches='tight')
        plt.close()
        
        print("✓ Все аналитические графики созданы успешно")
    except Exception as e:
        print(f"✗ Ошибка создания графиков: {e}")

# Создаем графики при запуске
create_analytics_charts()

@app.route("/")
def index():
    try:
        # Получаем параметры фильтрации из запроса
        page = request.args.get('page', 1, type=int)
        per_page = 50  # Количество записей на странице
        
        # Параметры фильтров
        country_filter = request.args.get('country', '').strip()
        category_filter = request.args.get('category', '').strip()
        city_search = request.args.get('city', '').strip()
        aqi_min = request.args.get('aqi_min', type=float)
        aqi_max = request.args.get('aqi_max', type=float)
        
        # Применяем фильтры
        filtered_df = df.copy()
        
        # Сначала конвертируем все числовые колонки в правильные типы
        numeric_columns = ['AQI_Value', 'CO_AQI_Value', 'Ozone_AQI_Value', 'NO2_AQI_Value', 'PM2.5_AQI_Value']
        for col in numeric_columns:
            if col in filtered_df.columns:
                filtered_df[col] = pd.to_numeric(filtered_df[col], errors='coerce')
        
        # Удаляем строки с NaN в AQI_Value перед фильтрацией
        filtered_df = filtered_df.dropna(subset=['AQI_Value'])
        
        if country_filter:
            filtered_df = filtered_df[filtered_df["Country"].astype(str).str.contains(country_filter, case=False, na=False)]
        
        if category_filter:
            filtered_df = filtered_df[filtered_df["AQI_Category"].astype(str) == category_filter]
        
        if city_search:
            filtered_df = filtered_df[filtered_df["City"].astype(str).str.contains(city_search, case=False, na=False)]
        
        if aqi_min is not None:
            filtered_df = filtered_df[filtered_df["AQI_Value"] >= float(aqi_min)]
        
        if aqi_max is not None:
            filtered_df = filtered_df[filtered_df["AQI_Value"] <= float(aqi_max)]
        
        # Топ загрязненных городов (из отфильтрованных данных или всех)
        if len(filtered_df) > 0:
            top_cities = filtered_df.sort_values(by="AQI_Value", ascending=False).head(10)
        else:
            # Используем исходный df, но убеждаемся что типы правильные
            df_for_top = df.copy()
            df_for_top["AQI_Value"] = pd.to_numeric(df_for_top["AQI_Value"], errors='coerce')
            df_for_top = df_for_top.dropna(subset=['AQI_Value'])
            top_cities = df_for_top.sort_values(by="AQI_Value", ascending=False).head(10)
        
        # Средние значения (из отфильтрованных данных)
        if len(filtered_df) > 0:
            # Все значения уже конвертированы в числовые типы
            avg_aqi = round(filtered_df["AQI_Value"].mean(), 2)
            avg_pm25 = round(filtered_df["PM2.5_AQI_Value"].mean(), 2)
            avg_no2 = round(filtered_df["NO2_AQI_Value"].mean(), 2)
            avg_ozone = round(filtered_df["Ozone_AQI_Value"].mean(), 2)
        else:
            avg_aqi = avg_pm25 = avg_no2 = avg_ozone = 0
        
        # Пагинация для отфильтрованных данных
        total_records = len(filtered_df)
        total_pages = math.ceil(total_records / per_page) if total_records > 0 else 1
        
        # Получаем данные для текущей страницы
        if total_records > 0:
            start_idx = (page - 1) * per_page
            end_idx = min(start_idx + per_page, total_records)
            paginated_df = filtered_df.iloc[start_idx:end_idx]
        else:
            paginated_df = pd.DataFrame()
        
        # Получаем уникальные значения для фильтров
        countries = sorted(df["Country"].unique().tolist())
        categories = sorted(df["AQI_Category"].unique().tolist())
        
        # Создаем строку параметров для пагинации
        filter_params = []
        if country_filter:
            filter_params.append(("country", country_filter))
        if category_filter:
            filter_params.append(("category", category_filter))
        if city_search:
            filter_params.append(("city", city_search))
        if aqi_min is not None:
            filter_params.append(("aqi_min", str(aqi_min)))
        if aqi_max is not None:
            filter_params.append(("aqi_max", str(aqi_max)))
        filter_query = "&".join([f"{k}={v}" for k, v in filter_params])
        
        # Функция для создания URL без определенного параметра
        def get_url_without_param(exclude_param):
            remaining = [f"{k}={v}" for k, v in filter_params if k != exclude_param]
            return "?" + "&".join(remaining) if remaining else "?"
        
        return render_template(
            "index.html",
            table=paginated_df.to_dict(orient="records"),
            top_cities=top_cities.to_dict(orient="records"),
            avg_aqi=avg_aqi,
            avg_pm25=avg_pm25,
            avg_no2=avg_no2,
            avg_ozone=avg_ozone,
            page=page,
            total_pages=total_pages,
            total_records=total_records,
            per_page=per_page,
            countries=countries,
            categories=categories,
            country_filter=country_filter,
            category_filter=category_filter,
            city_search=city_search,
            aqi_min=aqi_min if aqi_min is not None else '',
            aqi_max=aqi_max if aqi_max is not None else '',
            filter_query=filter_query,
            filter_params=filter_params,
            get_url_without_param=get_url_without_param
        )
    except Exception as e:
        return f"Ошибка при загрузке главной страницы: {str(e)}", 500

@app.route("/city/<name>")
def city(name):
    try:
        city_data = df[df["City"] == name]
        if city_data.empty:
            abort(404, description=f"Город '{name}' не найден")
        
        city_dict = city_data.iloc[0].to_dict()
        
        # Создаем графики для города
        city_name = city_dict["City"]
        
        # 1. Сравнение показателей города
        pollutants = ['CO_AQI_Value', 'Ozone_AQI_Value', 'NO2_AQI_Value', 'PM2.5_AQI_Value']
        city_values = [float(city_dict[p]) if pd.notna(city_dict[p]) else 0.0 for p in pollutants]
        avg_values = [float(pd.to_numeric(df[p], errors='coerce').mean()) for p in pollutants]
        labels = ['CO', 'Ozone', 'NO2', 'PM2.5']
        
        plt.figure(figsize=(12, 6))
        x = range(len(labels))
        width = 0.35
        plt.bar([i - width/2 for i in x], city_values, width, label=f'{city_name}', color='#e74c3c', alpha=0.8)
        plt.bar([i + width/2 for i in x], avg_values, width, label='Global Average', color='#3498db', alpha=0.8)
        plt.xlabel("Pollutants", fontsize=12, fontweight='bold')
        plt.ylabel("AQI Value", fontsize=12, fontweight='bold')
        plt.title(f"Pollutant Levels: {city_name} vs Global Average", fontsize=14, fontweight='bold')
        plt.xticks(x, labels)
        plt.legend()
        plt.grid(axis='y', alpha=0.3)
        plt.tight_layout()
        city_chart_path = os.path.join(STATIC_DIR, f"city_{name.replace(' ', '_')}_comparison.png")
        plt.savefig(city_chart_path, dpi=100, bbox_inches='tight')
        plt.close()
        
        # 2. Радиальная диаграмма показателей города
        fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(projection='polar'))
        categories = ['AQI', 'CO', 'Ozone', 'NO2', 'PM2.5']
        values = [
            float(city_dict['AQI_Value']) if pd.notna(city_dict['AQI_Value']) else 0.0,
            float(city_dict['CO_AQI_Value']) if pd.notna(city_dict['CO_AQI_Value']) else 0.0,
            float(city_dict['Ozone_AQI_Value']) if pd.notna(city_dict['Ozone_AQI_Value']) else 0.0,
            float(city_dict['NO2_AQI_Value']) if pd.notna(city_dict['NO2_AQI_Value']) else 0.0,
            float(city_dict['PM2.5_AQI_Value']) if pd.notna(city_dict['PM2.5_AQI_Value']) else 0.0
        ]
        # Нормализуем значения для радиальной диаграммы (макс 500)
        normalized_values = [float(v) / 500 * 100 if v > 0 else 0.0 for v in values]
        
        angles = [n / float(len(categories)) * 2 * 3.14159 for n in range(len(categories))]
        angles += angles[:1]
        normalized_values += normalized_values[:1]
        
        ax.plot(angles, normalized_values, 'o-', linewidth=2, color='#e74c3c')
        ax.fill(angles, normalized_values, alpha=0.25, color='#e74c3c')
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(categories)
        ax.set_ylim(0, 100)
        ax.set_title(f"Air Quality Indicators: {city_name}", fontsize=14, fontweight='bold', pad=20)
        plt.tight_layout()
        city_radar_path = os.path.join(STATIC_DIR, f"city_{name.replace(' ', '_')}_radar.png")
        plt.savefig(city_radar_path, dpi=100, bbox_inches='tight')
        plt.close()
        
        return render_template(
            "city.html", 
            city=city_dict,
            chart_path=f"/static/city_{name.replace(' ', '_')}_comparison.png",
            radar_path=f"/static/city_{name.replace(' ', '_')}_radar.png"
        )
    except Exception as e:
        return f"Ошибка при загрузке данных города: {str(e)}", 500

if __name__ == "__main__":
    print("\n" + "="*50)
    print("🌍 Air Pollution Dashboard запускается...")
    print("="*50)
    print(f"📊 Загружено записей: {len(df)}")
    print(f"🌐 Сервер будет доступен по адресу: http://127.0.0.1:5001")
    print("="*50 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5001)

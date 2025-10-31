import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import pandas as pd
import logging
from typing import List, Dict, Any, Callable, Optional

log = logging.getLogger(__name__)

class GeologyGUI:
    """Графический интерфейс для геологического моделирования"""
    
    def __init__(self):
        self.root = None
        self.result = None
        self.selection_mode = None
    
    def create_main_window(self):
        """Создает главное окно приложения"""
        self.root = tk.Tk()
        self.root.title("Геологическое моделирование")
        self.root.geometry("800x600")
        self.root.configure(bg='#f0f0f0')
        
        # Стили
        style = ttk.Style()
        style.configure('Title.TLabel', font=('Arial', 16, 'bold'), background='#f0f0f0')
        style.configure('Subtitle.TLabel', font=('Arial', 12, 'bold'), background='#f0f0f0')
        style.configure('Custom.TButton', font=('Arial', 10), padding=5)
        
        return self.root
    
    def show_csv_selection(self, csv_files: List[str]) -> str:
        """Окно выбора CSV файла"""
        self.result = None
        
        window = tk.Toplevel(self.root)
        window.title("Выбор CSV файла")
        window.geometry("600x400")
        window.transient(self.root)
        window.grab_set()
        
        # Заголовок
        title_label = ttk.Label(window, text="Выберите CSV файл для обработки", style='Title.TLabel')
        title_label.pack(pady=20)
        
        # Фрейм для списка файлов
        frame = ttk.Frame(window)
        frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Список файлов
        listbox = tk.Listbox(frame, font=('Arial', 11), selectmode=tk.SINGLE)
        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=listbox.yview)
        listbox.configure(yscrollcommand=scrollbar.set)
        
        for i, file in enumerate(csv_files):
            listbox.insert(tk.END, f"{i+1}. {file}")
        
        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Кнопки
        button_frame = ttk.Frame(window)
        button_frame.pack(pady=20)
        
        def on_select():
            selection = listbox.curselection()
            if selection:
                self.result = csv_files[selection[0]]
                window.destroy()
            else:
                messagebox.showwarning("Внимание", "Выберите файл из списка")
        
        def on_cancel():
            self.result = None
            window.destroy()
        
        ttk.Button(button_frame, text="Выбрать", command=on_select, style='Custom.TButton').pack(side=tk.LEFT, padx=10)
        ttk.Button(button_frame, text="Отмена", command=on_cancel, style='Custom.TButton').pack(side=tk.LEFT, padx=10)
        
        # Двойной клик для выбора
        listbox.bind('<Double-Button-1>', lambda e: on_select())
        
        window.wait_window()
        return self.result
    
    def show_settings_dialog(self, default_resolution: int, default_buffer: float) -> tuple:
        """Окно настроек модели"""
        self.result = None
        
        window = tk.Toplevel(self.root)
        window.title("Настройки модели")
        window.geometry("500x400")
        window.transient(self.root)
        window.grab_set()
        
        # Заголовок
        title_label = ttk.Label(window, text="Настройки геологической модели", style='Title.TLabel')
        title_label.pack(pady=20)
        
        # Фрейм для настроек
        settings_frame = ttk.Frame(window)
        settings_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Разрешение
        ttk.Label(settings_frame, text="Разрешение модели:", font=('Arial', 10)).grid(row=0, column=0, sticky=tk.W, pady=5)
        resolution_var = tk.StringVar(value=str(default_resolution))
        resolution_entry = ttk.Entry(settings_frame, textvariable=resolution_var, font=('Arial', 10))
        resolution_entry.grid(row=0, column=1, sticky=tk.W+tk.E, pady=5, padx=10)
        ttk.Label(settings_frame, text="(20-50 рекомендуется)", font=('Arial', 8), foreground='gray').grid(row=0, column=2, sticky=tk.W)
        
        # Буфер
        ttk.Label(settings_frame, text="Буферное пространство (м):", font=('Arial', 10)).grid(row=1, column=0, sticky=tk.W, pady=5)
        buffer_var = tk.StringVar(value=str(default_buffer))
        buffer_entry = ttk.Entry(settings_frame, textvariable=buffer_var, font=('Arial', 10))
        buffer_entry.grid(row=1, column=1, sticky=tk.W+tk.E, pady=5, padx=10)
        ttk.Label(settings_frame, text="(5-15 метров)", font=('Arial', 8), foreground='gray').grid(row=1, column=2, sticky=tk.W)
        
        # Режим линз
        ttk.Label(settings_frame, text="Режим моделирования линз:", font=('Arial', 10)).grid(row=2, column=0, sticky=tk.W, pady=5)
        lens_var = tk.StringVar(value="auto")
        
        lens_frame = ttk.Frame(settings_frame)
        lens_frame.grid(row=2, column=1, columnspan=2, sticky=tk.W+tk.E, pady=5, padx=10)
        
        ttk.Radiobutton(lens_frame, text="Автоматическое определение", variable=lens_var, value="auto").pack(anchor=tk.W)
        ttk.Radiobutton(lens_frame, text="С линзами", variable=lens_var, value="with_lenses").pack(anchor=tk.W)
        ttk.Radiobutton(lens_frame, text="Без линз", variable=lens_var, value="no_lenses").pack(anchor=tk.W)
        
        # Информация
        info_text = scrolledtext.ScrolledText(settings_frame, height=8, font=('Arial', 9), wrap=tk.WORD)
        info_text.grid(row=3, column=0, columnspan=3, sticky=tk.W+tk.E+tk.N+tk.S, pady=10)
        info_text.insert(tk.END, 
            "💡 Справка по настройкам:\n\n"
            "• Разрешение - влияет на качество и скорость построения модели.\n"
            "  Высокие значения = лучше качество, но медленнее расчет.\n\n"
            "• Буферное пространство - дополнительная область вокруг данных.\n"
            "  Нужно для корректного построения границ модели.\n\n"
            "• Режим линз:\n"
            "  - Авто: программа сама определит наличие линз\n"
            "  - С линзами: для прерывистых геологических тел\n"
            "  - Без линз: для непрерывных слоев"
        )
        info_text.config(state=tk.DISABLED)
        
        # Кнопки
        button_frame = ttk.Frame(window)
        button_frame.pack(pady=20)
        
        def on_ok():
            try:
                resolution = int(resolution_var.get())
                buffer = float(buffer_var.get())
                lens_mode = lens_var.get()
                
                if resolution < 10 or resolution > 200:
                    messagebox.showerror("Ошибка", "Разрешение должно быть от 10 до 200")
                    return
                
                if buffer <= 0:
                    messagebox.showerror("Ошибка", "Буфер должен быть положительным числом")
                    return
                
                self.result = (resolution, buffer, lens_mode)
                window.destroy()
                
            except ValueError:
                messagebox.showerror("Ошибка", "Проверьте правильность введенных значений")
        
        def on_cancel():
            self.result = None
            window.destroy()
        
        ttk.Button(button_frame, text="OK", command=on_ok, style='Custom.TButton').pack(side=tk.LEFT, padx=10)
        ttk.Button(button_frame, text="Отмена", command=on_cancel, style='Custom.TButton').pack(side=tk.LEFT, padx=10)
        
        settings_frame.columnconfigure(1, weight=1)
        window.wait_window()
        return self.result
    
    def show_ige_merging_dialog(self, df: pd.DataFrame, analyzer) -> pd.DataFrame:
        """Главное окно объединения ИГЭ"""
        self.result = df.copy()
        
        window = tk.Toplevel(self.root)
        window.title("Объединение инженерно-геологических элементов")
        window.geometry("900x700")
        window.transient(self.root)
        window.grab_set()
        
        # Заголовок
        title_label = ttk.Label(window, text="Объединение ИГЭ", style='Title.TLabel')
        title_label.pack(pady=10)
        
        # Фрейм с вкладками
        notebook = ttk.Notebook(window)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Вкладка 1: Список ИГЭ
        ige_frame = ttk.Frame(notebook)
        notebook.add(ige_frame, text="Список ИГЭ")
        
        self._create_ige_tab(ige_frame, df, analyzer)
        
        # Вкладка 2: Стратиграфический анализ
        strat_frame = ttk.Frame(notebook)
        notebook.add(strat_frame, text="Стратиграфический анализ")
        
        self._create_stratigraphy_tab(strat_frame, analyzer)
        
        # Вкладка 3: Автоматическое объединение
        auto_frame = ttk.Frame(notebook)
        notebook.add(auto_frame, text="Автообъединение")
        
        self._create_auto_merge_tab(auto_frame, df, analyzer)
        
        # Кнопки управления
        button_frame = ttk.Frame(window)
        button_frame.pack(pady=10)
        
        def on_apply():
            # Применяем все изменения
            window.destroy()
        
        def on_cancel():
            self.result = df  # Возвращаем исходные данные
            window.destroy()
        
        ttk.Button(button_frame, text="Применить изменения", command=on_apply, style='Custom.TButton').pack(side=tk.LEFT, padx=10)
        ttk.Button(button_frame, text="Отмена", command=on_cancel, style='Custom.TButton').pack(side=tk.LEFT, padx=10)
        
        window.wait_window()
        return self.result
    
    def _create_ige_tab(self, parent, df, analyzer):
        """Создает вкладку со списком ИГЭ"""
        # Treeview для отображения ИГЭ
        columns = ('№', 'Название ИГЭ', 'Точек', 'Скважины', 'Z мин', 'Z макс', 'Z сред', 'Статус')
        tree = ttk.Treeview(parent, columns=columns, show='headings', height=15)
        
        # Заголовки
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=80)
        
        tree.column('Название ИГЭ', width=200)
        tree.column('Скважины', width=150)
        
        # Данные
        unique_ige = df['ige_code'].unique()
        cutting_relationships = analyzer.find_cutting_relationships()
        
        for i, ige in enumerate(unique_ige, 1):
            ige_data = df[df['ige_code'] == ige]
            count = len(ige_data)
            boreholes = ", ".join(ige_data['borehole_name'].unique()[:3])  # Первые 3 скважины
            if len(ige_data['borehole_name'].unique()) > 3:
                boreholes += "..."
            
            z_min = ige_data['top_elevation'].min()
            z_max = ige_data['bottom_elevation'].max()
            z_avg = ige_data['top_elevation'].mean()
            
            # Статус
            is_cutting = any(ige in pair for pair in cutting_relationships for pair_layer in pair)
            status = "⚠️ Пересекается" if is_cutting else "✅ Норма"
            
            tree.insert('', tk.END, values=(
                i, ige, count, boreholes, 
                f"{z_min:.1f}", f"{z_max:.1f}", f"{z_avg:.1f}", status
            ))
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Кнопки управления
        button_frame = ttk.Frame(parent)
        button_frame.pack(fill=tk.X, pady=10)
        
        def on_manual_merge():
            selected = tree.selection()
            if len(selected) < 2:
                messagebox.showwarning("Внимание", "Выберите минимум 2 ИГЭ для объединения")
                return
            
            ige_to_merge = [tree.item(item)['values'][1] for item in selected]
            self._show_manual_merge_dialog(ige_to_merge, df)
        
        ttk.Button(button_frame, text="Объединить выбранные", command=on_manual_merge).pack(side=tk.LEFT, padx=5)
    
    def _create_stratigraphy_tab(self, parent, analyzer):
        """Создает вкладку стратиграфического анализа"""
        text_area = scrolledtext.ScrolledText(parent, wrap=tk.WORD, font=('Arial', 10))
        text_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        report = analyzer.get_stratigraphy_report()
        text_area.insert(tk.END, report)
        text_area.config(state=tk.DISABLED)
    
    def _create_auto_merge_tab(self, parent, df, analyzer):
        """Создает вкладку автоматического объединения"""
        # Группировка по стратиграфическим уровням
        ige_levels = {}
        for ige in df['ige_code'].unique():
            ige_data = df[df['ige_code'] == ige]
            avg_z_top = ige_data['top_elevation'].mean()
            level_key = round(avg_z_top * 2) / 2
            
            if level_key not in ige_levels:
                ige_levels[level_key] = []
            ige_levels[level_key].append(ige)
        
        sorted_levels = sorted(ige_levels.keys(), reverse=True)
        
        # Фрейм для выбора уровней
        level_frame = ttk.LabelFrame(parent, text="Стратиграфические уровни")
        level_frame.pack(fill=tk.X, padx=10, pady=5)
        
        level_vars = {}
        for level in sorted_levels:
            var = tk.BooleanVar()
            level_vars[level] = var
            
            level_str = f"Уровень Z≈{level:.1f} м: {len(ige_levels[level])} ИГЭ"
            chk = ttk.Checkbutton(level_frame, text=level_str, variable=var)
            chk.pack(anchor=tk.W, padx=5, pady=2)
        
        # Кнопки
        button_frame = ttk.Frame(parent)
        button_frame.pack(pady=10)
        
        def on_auto_merge():
            selected_levels = [level for level, var in level_vars.items() if var.get()]
            if not selected_levels:
                messagebox.showwarning("Внимание", "Выберите уровни для объединения")
                return
            
            # Выполняем автоматическое объединение
            for level in selected_levels:
                ige_list = ige_levels[level]
                if len(ige_list) > 1:
                    new_name = f"Уровень_{level:.1f}м_объединенный"
                    for old_ige in ige_list:
                        self.result.loc[self.result['ige_code'] == old_ige, 'ige_code'] = new_name
            
            messagebox.showinfo("Успех", f"Объединено ИГЭ на {len(selected_levels)} уровнях")
            parent.winfo_toplevel().destroy()
        
        ttk.Button(button_frame, text="Выполнить автообъединение", command=on_auto_merge).pack(side=tk.LEFT, padx=5)
    
    def _show_manual_merge_dialog(self, ige_to_merge: List[str], df: pd.DataFrame):
        """Диалог ручного объединения ИГЭ"""
        window = tk.Toplevel(self.root)
        window.title("Ручное объединение ИГЭ")
        window.geometry("600x500")
        window.transient(self.root)
        window.grab_set()
        
        # Заголовок
        title_label = ttk.Label(window, text="Объединение выбранных ИГЭ", style='Subtitle.TLabel')
        title_label.pack(pady=10)
        
        # Информация о выбранных ИГЭ
        info_text = scrolledtext.ScrolledText(window, height=10, wrap=tk.WORD)
        info_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        total_points = 0
        z_ranges = []
        
        for ige in ige_to_merge:
            ige_data = df[df['ige_code'] == ige]
            count = len(ige_data)
            total_points += count
            z_min = ige_data['top_elevation'].min()
            z_max = ige_data['bottom_elevation'].max()
            z_ranges.append((z_min, z_max))
            
            boreholes = ", ".join(ige_data['borehole_name'].unique())
            info_text.insert(tk.END, f"• {ige}\n")
            info_text.insert(tk.END, f"  Точек: {count}, Z: {z_min:.1f}-{z_max:.1f} м\n")
            info_text.insert(tk.END, f"  Скважины: {boreholes}\n\n")
        
        info_text.config(state=tk.DISABLED)
        
        # Поле для нового названия
        name_frame = ttk.Frame(window)
        name_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(name_frame, text="Новое название:").pack(side=tk.LEFT)
        name_var = tk.StringVar()
        name_entry = ttk.Entry(name_frame, textvariable=name_var, width=40)
        name_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # Предлагаем автоматическое название
        suggested_name = self._suggest_merged_name(ige_to_merge)
        name_var.set(suggested_name)
        
        # Кнопки
        button_frame = ttk.Frame(window)
        button_frame.pack(pady=10)
        
        def on_merge():
            new_name = name_var.get().strip()
            if not new_name:
                messagebox.showwarning("Внимание", "Введите название для объединенного ИГЭ")
                return
            
            # Выполняем объединение
            for old_ige in ige_to_merge:
                self.result.loc[self.result['ige_code'] == old_ige, 'ige_code'] = new_name
            
            messagebox.showinfo("Успех", f"ИГЭ объединены в '{new_name}'")
            window.destroy()
        
        def on_cancel():
            window.destroy()
        
        ttk.Button(button_frame, text="Объединить", command=on_merge).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Отмена", command=on_cancel).pack(side=tk.LEFT, padx=5)
    
    def _suggest_merged_name(self, ige_list: List[str]) -> str:
        """Предлагает название для объединенных ИГЭ"""
        if not ige_list:
            return "Объединенный_слой"
        
        # Анализируем общие части в названиях
        common_words = []
        first_name_words = ige_list[0].split('_')
        
        for word in first_name_words:
            if all(word in ige for ige in ige_list):
                common_words.append(word)
        
        if common_words:
            return "_".join(common_words) + "_объединенный"
        else:
            first_word = first_name_words[0] if first_name_words else "Слой"
            return f"{first_word}_объединенный"
    
    def show_progress_dialog(self, title: str, message: str):
        """Окно прогресса"""
        window = tk.Toplevel(self.root)
        window.title(title)
        window.geometry("400x150")
        window.transient(self.root)
        window.grab_set()
        
        ttk.Label(window, text=message, font=('Arial', 11)).pack(pady=20)
        
        progress = ttk.Progressbar(window, mode='indeterminate')
        progress.pack(fill=tk.X, padx=20, pady=10)
        progress.start()
        
        return window
    
    def show_results_dialog(self, results: Dict[str, Any]):
        """Окно результатов"""
        window = tk.Toplevel(self.root)
        window.title("Результаты обработки")
        window.geometry("600x400")
        window.transient(self.root)
        
        title_label = ttk.Label(window, text="Обработка завершена!", style='Title.TLabel')
        title_label.pack(pady=20)
        
        text_area = scrolledtext.ScrolledText(window, wrap=tk.WORD, font=('Arial', 10))
        text_area.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        result_text = "📊 РЕЗУЛЬТАТЫ ОБРАБОТКИ:\n\n"
        
        if 'layers' in results:
            result_text += f"• Создано поверхностей: {results['layers']}\n"
        if 'stl_files' in results:
            result_text += f"• Экспортировано STL файлов: {len(results['stl_files'])}\n"
        if 'time' in results:
            result_text += f"• Время расчета: {results['time']:.1f} сек\n"
        
        result_text += "\n📁 СОЗДАННЫЕ ФАЙЛЫ:\n\n"
        
        if 'stl_files' in results:
            for stl_file in results['stl_files']:
                result_text += f"• {stl_file}\n"
        
        text_area.insert(tk.END, result_text)
        text_area.config(state=tk.DISABLED)
        
        ttk.Button(window, text="OK", command=window.destroy).pack(pady=10)

# Глобальный экземпляр GUI
gui = GeologyGUI()

# Функции-обертки для совместимости с существующим кодом
def ask_lens_mode_gui() -> str:
    """Графический выбор режима линз"""
    root = gui.create_main_window()
    root.withdraw()  # Скрываем главное окно
    
    # Используем диалог настроек, но только для режима линз
    result = gui.show_settings_dialog(20, 10.0)
    if result:
        return result[2]  # lens_mode
    return "auto"

def manual_ige_merging_gui(df: pd.DataFrame, analyzer) -> pd.DataFrame:
    """Графическое объединение ИГЭ"""
    root = gui.create_main_window()
    root.withdraw()
    
    return gui.show_ige_merging_dialog(df, analyzer)

def show_progress_gui(title: str, message: str):
    """Показ прогресса в GUI"""
    if not gui.root:
        gui.create_main_window()
        gui.root.withdraw()
    
    return gui.show_progress_dialog(title, message)

def show_results_gui(results: Dict[str, Any]):
    """Показ результатов в GUI"""
    if not gui.root:
        gui.create_main_window()
        gui.root.withdraw()
    
    gui.show_results_dialog(results)
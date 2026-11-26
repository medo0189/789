import customtkinter as ctk
import sqlite3
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from datetime import date

# ===== الإعدادات والثيم =====
ctk.set_appearance_mode("Dark")  # ممكن تغيرها لـ Light
ctk.set_default_color_theme("blue")

# ===== البيانات بتاعتك =====
K_FACTORS = {
    "Head / Brain": 0.0021, "Neck": 0.0059, "Chest": 0.014,
    "Abdomen": 0.015, "Pelvis": 0.015, "Abdomen & Pelvis": 0.015,
}

EXAM_DATA = {
    "أشعة على الصدر (Chest X-Ray)": {"modality": "X-Ray", "dose": 0.1, "k_key": "Chest"},
    "أشعة بانوراما للأسنان (Dental Panoramic)": {"modality": "X-Ray", "dose": 0.01, "k_key": "Head / Brain"},
    "أشعة على الأطراف (Extremity X-Ray)": {"modality": "X-Ray", "dose": 0.001, "k_key": "Head / Brain"},
    "أشعة مقطعية على المخ (CT Head)": {"modality": "CT", "dose": 2.0, "k_key": "Head / Brain"},
    "أشعة مقطعية على الصدر (CT Chest)": {"modality": "CT", "dose": 7.0, "k_key": "Chest"},
    "أشعة مقطعية على البطن والحوض (CT Abdomen & Pelvis)": {"modality": "CT", "dose": 12.5, "k_key": "Abdomen & Pelvis"},
    "أشعة مقطعية بالصبغة متعددة المراحل (Multiphase CT)": {"modality": "CT", "dose": 25.0, "k_key": "Abdomen & Pelvis"},
    "السونار (Ultrasound)": {"modality": "US", "dose": 0.0, "k_key": None},
    "الرنين المغناطيسي (MRI)": {"modality": "MRI", "dose": 0.0, "k_key": None},
}

ALTERNATIVES = {
    "CT Head": "ممكن MRI - أدق ومفيش إشعاع",
    "CT Chest": "ممكن Chest X-Ray أو MRI",
    "CT Abdomen & Pelvis": "الأفضل Ultrasound أو MRI",
    "Multiphase": "خطر! قلل المراحل أو استخدم MRI",
}

# ===== قاعدة البيانات =====
conn = sqlite3.connect("radiation.db")
conn.execute("""CREATE TABLE IF NOT EXISTS exams (
    patient_id TEXT, patient_name TEXT, hospital TEXT,
    exam_type TEXT, modality TEXT, dose REAL, dlp REAL, exam_date DATE
)""")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Smart Radiation Tracker - ALARA System ")
        self.geometry("1000x700")

        # ===== العنوان فوق =====
        self.title_label = ctk.CTkLabel(self, text=" Smart Radiation Tracker", font=("Arial", 28, "bold"))
        self.title_label.pack(pady=15)
        self.sub_label = ctk.CTkLabel(self, text="Effective Dose = DLP × k-factor | مبدأ ALARA", font=("Arial", 14))
        self.sub_label.pack()

        # ===== الفريم الرئيسي - قسمين =====
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(padx=20, pady=20, fill="both", expand=True)

        # --- اليمين: إدخال ---
        self.left = ctk.CTkFrame(self.main_frame)
        self.left.pack(side="left", padx=10, pady=10, fill="both", expand=True)

        ctk.CTkLabel(self.left, text="تسجيل فحص جديد", font=("Arial", 18, "bold")).pack(pady=10)

        self.entry_id = ctk.CTkEntry(self.left, placeholder_text=" المريض رقم/  القومي الرقم ")
        self.entry_id.pack(padx=15, pady=5, fill="x")
        self.entry_name = ctk.CTkEntry(self.left, placeholder_text="المريض اسم")
        self.entry_name.pack(padx=15, pady=5, fill="x")
        self.entry_hospital = ctk.CTkEntry(self.left, placeholder_text=" المستشفى اسم")
        self.entry_hospital.pack(padx=15, pady=5, fill="x")

        self.combo_exam = ctk.CTkComboBox(self.left, values=list(EXAM_DATA.keys()), width=350)
        self.combo_exam.pack(padx=15, pady=10)
        self.combo_exam.set("أشعة مقطعية على الصدر (CT Chest)")

        self.entry_dlp = ctk.CTkEntry(self.left, placeholder_text="DLP من الجهاز (اختياري - للـ CT فقط)")
        self.entry_dlp.pack(padx=15, pady=5, fill="x")

        self.btn_add = ctk.CTkButton(self.left, text="سجل الفحص ", command=self.add_exam, height=40, font=("Arial", 16, "bold"))
        self.btn_add.pack(padx=15, pady=15, fill="x")

        self.btn_show = ctk.CTkButton(self.left, text="عرض تقرير المريض ", command=self.show_report, fg_color="green", height=40)
        self.btn_show.pack(padx=15, pady=5, fill="x")

        # --- الشمال: النتيجة والتنبيه ---
        self.right = ctk.CTkFrame(self.main_frame)
        self.right.pack(side="right", padx=10, pady=10, fill="both", expand=True)

        ctk.CTkLabel(self.right, text="تقرير المريض والتنبيه الذكي", font=("Arial", 18, "bold")).pack(pady=10)

        self.result_box = ctk.CTkTextbox(self.right, height=180)
        self.result_box.pack(padx=15, pady=5, fill="x")

        # دايرة الحالة - أخضر / أصفر / أحمر
        self.status_label = ctk.CTkLabel(self.right, text=" GREEN - آمن", font=("Arial", 22, "bold"), text_color="green")
        self.status_label.pack(pady=10)

        self.alert_label = ctk.CTkLabel(self.right, text="ادخل رقم المريض واضغط عرض التقرير", font=("Arial", 14), wraplength=350)
        self.alert_label.pack(pady=5)

        # مكان الرسم البياني
        self.chart_frame = ctk.CTkFrame(self.right)
        self.chart_frame.pack(padx=10, pady=10, fill="both", expand=True)

    def add_exam(self):
        pid = self.entry_id.get()
        name = self.entry_name.get()
        hosp = self.entry_hospital.get()
        exam = self.combo_exam.get()
        dlp_text = self.entry_dlp.get()

        if not pid:
            self.alert_label.configure(text=" دخل رقم المريض الأول")
            return

        info = EXAM_DATA[exam]
        dose = info["dose"]
        dlp_val = 0
        # حساب بـ DLP لو موجود
        if dlp_text and info["modality"] == "CT" and info["k_key"]:
            try:
                dlp_val = float(dlp_text)
                k = K_FACTORS[info["k_key"]]
                dose = dlp_val * k
            except:
                pass

        conn.execute("INSERT INTO exams VALUES (?,?,?,?,?,?,?,?)",
                     (pid, name, hosp, exam, info["modality"], dose, dlp_val, str(date.today())))
        conn.commit()
        self.alert_label.configure(text=f"تم التسجيل \n{exam}\nالجرعة: {dose:.2f} mSv")
        self.show_report()

    def show_report(self):
        pid = self.entry_id.get()
        if not pid:
            return
        cur = conn.cursor()
        cur.execute("SELECT exam_type, dose, exam_date, hospital FROM exams WHERE patient_id=?", (pid,))
        rows = cur.fetchall()
        if not rows:
            self.result_box.delete("1.0", "end")
            self.result_box.insert("end", "مفيش فحوصات للمريض ده")
            return

        total_year = sum(r[1] for r in rows if str(date.today().year) in r[2])
        total_all = sum(r[1] for r in rows)

        # عرض في التكست بوكس
        text = f"إجمالي السنة: {total_year:.2f} mSv\nإجمالي تراكمي: {total_all:.2f} mSv\nعدد الفحوصات: {len(rows)}\n\n"
        for r in rows:
            text += f"- {r[0]} | {r[1]:.2f} mSv | {r[2]} | {r[3]}\n"
        self.result_box.delete("1.0", "end")
        self.result_box.insert("end", text)

        # نظام الألوان ALARA
        if total_year > 50 or total_all > 100:
            self.status_label.configure(text=" RED - خطر تراكمي", text_color="red")
            self.alert_label.configure(text=" الـ AI يرفض CT تاني!\nاستخدم MRI أو Ultrasound\nممنوع إلا لو حياة المريض في خطر")
        elif total_year >= 20:
            self.status_label.configure(text=" YELLOW - تحذير", text_color="orange")
            self.alert_label.configure(text=" تنبيه للدكتور: المريض قرب من الحد\nفكر في بديل آمن قبل CT جديد")
        else:
            self.status_label.configure(text=" GREEN - آمن", text_color="green")
            self.alert_label.configure(text=" الجرعة في الأمان\nكمل بمبدأ ALARA")

        # رسم بياني
        for widget in self.chart_frame.winfo_children():
            widget.destroy()
        fig, ax = plt.subplots(figsize=(4, 2.2))
        fig.patch.set_facecolor("#242424")
        ax.set_facecolor("#242424")
        doses = [r[1] for r in rows]
        labels = [r[0][:12] for r in rows]
        colors = ["red" if d > 10 else "orange" if d > 2 else "green" for d in doses]
        ax.bar(labels, doses, color=colors)
        ax.set_ylabel("mSv", color="white")
        ax.tick_params(colors="white", labelsize=7)
        plt.xticks(rotation=20)
        plt.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

if __name__ == "__main__":
    app = App()
    app.mainloop()
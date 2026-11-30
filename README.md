# Health Age Streamlit Project

تطبيق تعليمي ثنائي اللغة لمشروع الشبكات العصبية والتعلم العميق. يستقبل بيانات صحية ونمط حياة، يحسب BMI ومستوى النشاط، ثم يستخدم FT-Transformer لإنتاج العمر الصحي التقديري ومحاكاة تغيير بعض العادات.

## بنية المشروع

```text
PR433/
├── app.py                         # Streamlit UI
├── model_adapter.py               # Model loading and inference
├── requirements.txt               # Pinned runtime dependencies
├── README.md
├── model/                         # Exported model bundle
│   ├── ft_transformer_model.keras
│   ├── preprocessor.joblib
│   └── feature_schema.json
└── training/
    └── train_ft_transformer_colab.py  # Colab training/export script
```

The `.venv` directory is a local Python environment and is intentionally not part of the source files to submit or share.

## التشغيل المحلي

يفضل استخدام Python 3.11 على Windows:

```powershell
cd D:\2026\433\PR433
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

يفتح التطبيق عادة على `http://localhost:8501`.

## حزمة النموذج

يجب أن توجد الملفات الثلاثة الأساسية داخل `model/`. يتأكد `model_adapter.py` من أن النموذج والحزمة يستخدمان 12 خاصية بنفس الترتيب:

- خمس خصائص رقمية: الطول، الوزن، BMI، الضغط الانقباضي، الضغط الانبساطي.
- سبع خصائص تصنيفية: الجنس، النشاط، التدخين، الكحول، الغذاء، النوم، التوتر.

إذا لم توجد الحزمة، يعرض التطبيق تقديرًا تجريبيًا واضح العلامة أثناء التطوير. عند وجودها، يستخدم التطبيق النموذج الحقيقي.

تستخدم حزمة التدريب `KNNImputer` للخصائص الرقمية الناقصة، و`SimpleImputer` للقيم التصنيفية، ثم تحفظ المعالجات داخل `preprocessor.joblib` لإعادة استخدامها أثناء التنبؤ.

## إعادة التدريب في Colab

انسخ `training/train_ft_transformer_colab.py` إلى Google Colab وشغّله من البداية. ينتج السكربت:

```text
model_bundle.zip
```

بعد تنزيله وفك ضغطه، استبدل مجلد `model/` المحلي بالمجلد الجديد. السكربت يستخدم ترميزًا فئويًا ثابتًا حتى لا يتضخم عدد الخصائص أو يستهلك الذاكرة. وتحتوي الحزمة الجديدة أيضًا على `training_curves.png` و`training_history.json` و`evaluation_metrics.json` لاستخدامها في التقرير.

يتضمن التدريب تجربة مقارنة قابلة للتكرار بين نموذج بكتلة Transformer واحدة ونموذج بكتلتين، مع تثبيت نفس تقسيم البيانات والمعالجة، ثم اختيار النموذج الأفضل تلقائيًا حسب قيمة MAE على مجموعة الاختبار. كما تحفظ الحزمة منحنيات النموذج المختار ونتائج المقارنة.

## الاختبار

لاختبار تحميل النموذج:

```powershell
python -c "from model_adapter import load_artifacts; model,bundle=load_artifacts(); print(model is not None, bundle is not None, model.input_shape[-1] if model else None)"
```

النتيجة المتوقعة:

```text
True True 12
```

للتحقق من نوع المعالج المستخدم فعليًا:

```powershell
.venv\Scripts\python.exe -c "from model_adapter import load_artifacts; model,bundle=load_artifacts(); print('Model loaded:', model is not None); print('Bundle loaded:', bundle is not None); print('Imputer:', type(bundle['num_imputer']).__name__ if bundle else None); print('Features:', model.input_shape[-1] if model is not None else None)"
```

النتيجة المطلوبة هي `Model loaded: True` و`Bundle loaded: True` و`Imputer: KNNImputer` و`Features: 12`.

## ملاحظة علمية

البيانات المستخدمة اصطناعية، والهدف `Age (years)` هو العمر الزمني. لذلك الاسم الأدق للناتج هو `Estimated Health Age` أو `العمر الصحي التقديري`. النظام تعليمي وليس أداة تشخيص طبي.


خطوات النشر على Streamlit Community Cloud:
أنشئ مستودعًا جديدًا على GitHub (مثلاً health-age-app) وارفع له ملفات المشروع:
powershell
git remote add origin https://github.com/<USERNAME>/<REPO>.git
git push -u origin main
ادخل إلى share.streamlit.io وسجّل الدخول بحساب GitHub.
اضغط Create app ← اختر المستودع والفرع main ← حدد الملف الرئيسي:
Main file path: app.py
من Advanced settings اختر Python 3.11 ثم اضغط Deploy.

إذا أردت أن أساعدك في تعديل requirements.txt إلى tensorflow-cpu (لتقليل استهلاك الذاكرة وتسريع النشر) أو تجهيز أوامر الرفع بمجرد إنشاء المستودع على GitHub، أخبرني.
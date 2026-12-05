# التشغيل على Colab

1. اربط Drive واحفظ المخرجات في `/content/drive/MyDrive/factory`.
2. شغّل `colab/render.ipynb` بالترتيب: التحقق، تثبيت Blender 4.2.9، بناء المشهد، الرندر، التجميع.
3. الأصوات تُولَّد مرة واحدة وتُخزَّن بالمفتاح في `cache/voices`؛ لا تُعاد إلا إذا تغيّر النص.
4. الاستئناف: أعد تشغيل الخلايا بعد انقطاع الجلسة؛ المشاهد المكتملة تُتخطى.

## أين تضع المفاتيح

- لا يحتاج البحث عن الموسيقى إلى أي مفتاح: `factory/music/openverse.py` يستعمل Openverse العام
  (https://api.openverse.org) ويقبل ما ترخيصه CC0 أو CC-BY أو CC-BY-SA فقط، ويسجّل الرصيد والرابط الأصلي.
- لا تُكتب أي أسرار داخل الملفات المدفوعة.

## ما يحتاج GPU

- توليد الكلام (Chatterbox) ورندر Blender. التحقق وباني المكعبات يعملان على CPU.

## الرندر على الكرت

- تفضيلات جهاز الكرت ليست داخل `.blend`، لذلك `blender -b scene.blend -a` يرندر على المعالج دائمًا. الرندر يمرّ بـ`factory/blender/render_scene.py` الذي يفعّل الكرت في نفس العملية، ويطبع `RENDER_DEVICE OPTIX devices=['Tesla T4']`، ويتوقف بالرمز 2 إن لم يجد كرتًا.
- أشهر عطل في Colab: `LD_PRELOAD` يحمل `libtcmalloc` فيمنع Blender من رؤية CUDA (`cuInit Failed ret: 100`). الخلية الأولى تحذفه قبل أي شيء.
- للتشخيص: `blender -b --factory-startup --python-expr "import _cycles; print(_cycles.available_devices('CUDA'))"`.
- الإعدادات المحفوظة في `.blend`: 24 عيّنة، denoise، adaptive sampling، 4 ارتدادات كحد أقصى.

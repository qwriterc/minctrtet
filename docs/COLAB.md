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

## تسريع بلا خسارة جودة

مأخوذة من دليل Cycles الرسمي (docs.blender.org، صفحات performance وsampling وlight_paths):

- **Persistent Data** يبقي بيانات المشهد في الذاكرة بين الإطارات، وهو أسرع مكسب للرسوم المتحركة
  (https://docs.blender.org/manual/en/latest/render/cycles/render_settings/performance.html).
- **Denoiser: OpenImageDenoise** هو الأعلى جودة حسب الدليل، و`Automatic` يفضّله أصلًا؛ لا تستعمل
  `OptiX` denoiser على T4 في كولاب فقد يفشل بـ`Failed to create OptiX denoiser`.
- **Caustics** مصدر ضجيج موثّق؛ يُطفأ لأن المشهد لا زجاج فيه ولا ماء
  (https://docs.blender.org/manual/en/latest/render/cycles/render_settings/light_paths.html).
- **Clamp Indirect = 10** وقيمة `Filter Glossy = 1` تقلّلان الوميض فيأخذ المنعّم وقتًا أقل.
- **Light Tree** يقلّل الضجيج على حساب زمن أطول لكل عيّنة، فإبقاؤه يخدم الجودة
  (https://docs.blender.org/manual/en/latest/render/cycles/render_settings/sampling.html).
- لا تخفض `resolution_percentage` ولا العيّنات إن أردت الجودة كما هي؛ الخسارة في الدقة أو العيّنات
  تظهر في الصورة، بخلاف ما سبق.

### تجربة EEVEE في كولاب

EEVEE أسرع بكثير من Cycles على الكرت، لكنه يحتاج سياق GPU عبر EGL. في كولاب:

```bash
!apt-get -qq install -y libegl1 libegl-mesa0
!mkdir -p /tmp/xdg
!export PYOPENGL_PLATFORM=egl XDG_RUNTIME_DIR=/tmp/xdg
!__EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json \
  EGL_PLATFORM=device blender -b build/scenes/demo.blend \
  -P factory/blender/render_scene.py -- --out /content/ee --frames 1-1 --engine eevee --samples 24
# بعد نجاح الإطار الواحد، الكل بنفس الخيارات:
!BLENDER=blender python3 -m factory.cli render scripts/demo/project.json \
  --scene build/scenes/demo.blend --chunk 24 --engine eevee --samples 24
```

إن طبع `RENDER_DEVICE EEVEE` ثم `RENDER_DONE` فالمسار يعمل، واحكم على الزمن من `RENDER_TIMING`.
إن ظهر `Couldn't open libEGL.so.1` فالمكتبة ناقصة، وإن ظهر `Couldn't find current GLX or EGL context`
فالسائق لا يمنح سياقًا بلا شاشة — ارجع إلى Cycles.

### رندر على دفعات

```bash
for r in 1-48 49-96 97-144 145-192 193-240 241-288; do
  blender -b build/scenes/demo.blend -P factory/blender/render_scene.py -- \
    --out /content/out --frames "$r" --resume || break
done
```

`--resume` يتجاوز الإطارات الموجودة، فإذا سقطت الجلسة أو أوقفتها تكمل من حيث توقفت.
ارندر في `/content/out` لا على Drive، وانسخ النتيجة بعد الانتهاء.

### إذا كان الإطار بطيئًا بشكل غير معقول
سطر `RENDER_TIMING … per_frame=` من الخلية 6 يقول الزمن الحقيقي للإطار، وسطر `RENDER_GPU mem=` يقول
ذاكرة الكرت أثناء الرندر. مشهد العرض هنا 19 جسمًا و146 مثلثًا، فالإطار على T4 يجب أن يكون ثوانٍ لا دقيقة.
إن كان بطيئًا: جرّب `--backend cuda` أو `--backend optix` (الافتراضي `auto` يجرّب CUDA أولًا لأن OptiX
قد يفشل على سائقات كولاب كما ظهر في `Failed to create OptiX denoiser`)، وإن انقطع الرندر أعد التشغيل
بـ`--resume` فيتجاوز الإطارات الموجودة بدل إعادة الـ288 من الصفر.

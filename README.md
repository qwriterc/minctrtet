# مصنع قوالب الفيديو

مصنع يحوّل نصًّا مكتوبًا إلى مشهد مكعبات جاهز للرندر: ملف مشروع واحد يحدّد الشخصيات
والمواقع والكاميرا والأسطر، وبوابات فحص توقف أي خطأ قبل استهلاك وقت الرندر.

## التشغيل السريع

    python3 -m factory.cli validate scripts/demo/project.json
    python3 -m factory.cli model scripts/demo/project.json
    BLENDER=blender python3 -m factory.cli scene scripts/demo/project.json
    BLENDER=blender python3 -m factory.cli render scripts/demo/project.json --scene build/scenes/demo.blend
    python3 -m unittest discover -s tests

`model` ينتج ملفات `.bbmodel` لكل شخصية، و`scene` يبني مشهد Blender ويحفظ `.blend`
دون أي رندر. `render` يرندر الإطارات على دفعات (`--chunk`، الافتراضي 48) مع `--resume`،
فإن توقفت الجلسة أكملت من حيث وقفت بدل أن تعيد من الصفر.

## البوابات

| البوابة | ما تمنعه |
|---|---|
| العقد | تعديل قالب المشهد بعد قفله بالبصمات |
| المخطط | حقول ناقصة أو قيم خارج المسموح |
| العلامة | أي اسم لعبة أو علامة أخرى في نص منشور |
| المواقع | تصادم شخصيتين أو خروجهما عن الكادر |
| الزمن | تراكب كلام شخصية واحدة، أو سطر خارج المشاهد |
| الترخيص | موسيقى بلا رصيد، أو ترخيص NC/ND |

كل خطأ يخرج بسطر واحد: رمز، المشكلة، الحل.

## البنية

    schema/            عقد المشهد
    template/          القالب والألوان وبصماته المقفلة
    factory/           المولّد والمدفّقات وسطر الأوامر
    characters/        مكتبة الشخصيات
    scripts/           السكريبت وملف المشروع، و`render_stage.sh` لتسجيل مشهد Luanti
    luanti/mods/       مودَّا Luanti: التسجيل داخل اللعبة والاسترجاع
    colab/             دفتر الرندر على كرت كولاب
    vendor/            أدوات GPL-3 معزولة (Blockbench وMCprep) مع ترخيصها ورقاعها
    docs/              المعمارية وColab والترخيص
    tests/             اختبارات الوحدات

## مسار Luanti (تصوير المشهد)

Luanti يعمل بلا واجهة على شاشة وهمية ويسجّل بالبكسل الحقيقي:

    ./scripts/render_stage.sh <world> <seconds> out.mp4

يحتاج VoxeLibre 0.92.4 (`6215d4da27900874959ff586fb266091be3d4161b9d4f5d27ce0d0cdc49f1af2`)
وMeshport v0.2.5 (`90b96997918a59f3417595f193f1deee0414b83e052491ab2be5e45ea6cd2181`)،
وكلتاهما من ContentDB، والدفاتر تحقّق البصمة قبل أي تثبيت.
`factory/blender/import_stage.py` يفتح المشهد الناتج داخل Blender ليقيس الزمن والإطارات
دون رندر.

## الأدوات الخارجية

Blockbench يُستدعى بلا واجهة لتحويل `.bbmodel` إلى glTF، وMCprep يُفعّل داخل Blender
بلا واجهة لتجهيز المواد. كلاهما GPL-3 وموضعهما في `vendor/` مع ترخيصه ورقاعنا، منفصلًا
عن كود المصنع.

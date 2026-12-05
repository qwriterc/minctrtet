# المعمارية

المصنع خطّ واحد من النص إلى مشهد جاهز، وكل خطوة تُفحص قبل التي بعدها.

    script.txt ──hash──► project.json ──validate──► models (.bbmodel)
                                                  │
                                    Blockbench ───┴──► glTF/OBJ
                                                  │
                                        Blender build_scene ──► .blend
                                                                 │
                                                        Colab: render + ffmpeg

## الوحدات

| الوحدة | المسؤولية | ما لا تفعله |
|---|---|---|
| `factory/validators/*` | بوابات قبل الرندر | لا تعدّل المشروع |
| `factory/voxel/*` | هندسة المكعبات وتصدير bbmodel | لا تعرف الأصوات |
| `factory/blockbench/convert.py` | تحويل الصيغ عبر Blockbench بلا واجهة | لا تنفّذ منطق المشهد |
| `factory/blender/build_scene.py` | بناء `.blend` وإضاءة وكاميرا | لا ترندر |
| `factory/blender/import_stage.py` | فتح مشهد Luanti المسجّل وقياس الزمن والإطارات | لا ترندر |
| `luanti/mods/factory_recording` | تسجيل الأدوار داخل اللعبة إلى JSON | لا تبني هندسة |
| `luanti/mods/factory_playback` | إعادة تشغيل سجل الأدوار فوق عالم جاهز | لا تسجّل جديدًا |
| `factory/audio/tts.py` | توليد الكلام وتخزينه بالمفتاح | لا تخلط المسار الصوتي |
| `factory/audio/rhubarb.py` | حركات الفم من الصوت | لا تولّد صوتًا |
| `factory/music/openverse.py` | بحث الموسيقى وفحص ترخيصها | لا تنزّل بلا رصيد |
| `factory/characters.py` | مكتبة شخصيات أصلية | لا تحتوي أي أصل لعبة |

## القرارات

- التخزين المؤقت بالبصمة لا بالـseed: نفس الـseed لا يعطي نفس البايتات بين أنواع كروت GPU.
- القالب مقفول ببصمات: النموذج المربوط يملأ ولا يعدّل البنية.
- أدوات GPL-3 في `vendor/` فقط، تُقاد من الخارج، ولا تُستورد داخل كودنا.
- `vendor/gpl-mcprep/0001-disable-telemetry.patch` يعطّل التتبّع، ويصلح معه خطأ MCprep 3.6.3 نفسه:
  عندما يكون التتبّع معطّلًا يعيد مغلّف العمليات `None` بدل نتيجة العملية، فيرفض Blender 4.2 العملية
  (`Function.result expected a set, not a NoneType`). الرقعة تجعل الفرع يعيد `res`.
- Rhubarb يعمل بمدرّك `phonetic` لا `pocketSphinx`: الأول لغوي محايد، والثاني إنجليزي فقط، ونصوصنا عربية.
- `outliner` في `.bbmodel` قائمة بصمات قطع لا كائنات: كائن بلا `children` يُنشئ مجموعة بنفس البصمة
  فتختلط بالقطعة داخل Blockbench، ويخرج OBJ فارغًا. صُحّح فصار glTF يعطي ٦ عقد وOBJ ستة أجسام.

## المصادر الرسمية التي راجعناها

| المعلومة | ما تحقّق منه | المصدر |
|---|---|---|
| VoxeLibre 0.92.4 | `sha256 = 6215d4da27900874959ff586fb266091be3d4161b9d4f5d27ce0d0cdc49f1af2` و`url = https://cdn.content.luanti.org/uploads/3e11bd7181.zip` | https://content.luanti.org/api/packages/Wuzzy/mineclone2/releases/39534/ |
| Meshport v0.2.5 | `sha256 = 90b96997918a59f3417595f193f1deee0414b83e052491ab2be5e45ea6cd2181` و`url = https://cdn.content.luanti.org/uploads/daff715858.zip` | https://content.luanti.org/api/packages/random_geek/meshport/releases/30440/ |
| أعلام Luanti | `--gameid`، `--world`، `--worldname`، `--go` موجودة؛ `--noecd` غير موجودة إطلاقًا | https://github.com/luanti-org/luanti/blob/master/src/main.cpp |
| Blockbench v5.2.4 | الوسم موجود، بصمة `a9603c8f144de07ef2fad03102fe0ef648ff014e`، والترخيص GPL-3 | https://github.com/JannisX11/blockbench/releases/tag/v5.2.4 |
| MCprep 3.6.3 | الأصل `MCprep_addon_3.6.3.zip` موجود، والترخيص GPL-3 | https://github.com/Moo-Ack-Productions/MCprep/releases/tag/3.6.3 |
| Rhubarb | `-f/--exportFormat`، `-o/--output`، `-r/--recognizer`، `-d/--dialogFile` مطابقة لما في `factory/audio/rhubarb.py` | https://github.com/DanielSWolf/rhubarb-lip-sync/blob/master/README.adoc |
| Chatterbox | `ChatterboxTTS.from_pretrained(device=...)` و`model.generate(text, ...)` و`model.sr` | https://github.com/resemble-ai/chatterbox |
| أكواد تراخيص Openverse | الأكواد هي `by`، `by-sa`، `by-nd`، `by-nc`… و`cc0`، `pdm` — وليست `cc-by` | https://github.com/WordPress/openverse/blob/main/api/api/constants/licenses.py |

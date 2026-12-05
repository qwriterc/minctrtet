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
| `factory/audio/tts.py` | توليد الكلام وتخزينه بالمفتاح | لا تخلط المسار الصوتي |
| `factory/audio/rhubarb.py` | حركات الفم من الصوت | لا تولّد صوتًا |
| `factory/music/openverse.py` | بحث الموسيقى وفحص ترخيصها | لا تنزّل بلا رصيد |
| `factory/characters.py` | مكتبة شخصيات أصلية | لا تحتوي أي أصل لعبة |

## القرارات

- التخزين المؤقت بالبصمة لا بالـseed: نفس الـseed لا يعطي نفس البايتات بين أنواع كروت GPU.
- القالب مقفول ببصمات: النموذج المربوط يملأ ولا يعدّل البنية.
- أدوات GPL-3 في `vendor/` فقط، تُقاد من الخارج، ولا تُستورد داخل كودنا.

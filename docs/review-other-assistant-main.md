# مراجعة نسخة المساعد التاني (فرع main) — 9 ديسمبر 2026

مراجعة قراءة فقط للكود على فرع `main` (آخر إيداع 586722f، 8 ديسمبر 2026).
ما اتعملش أي دمج أو نشر أو تعديل. الكود ما اتشغّلش؛ المراجعة من قراءة النصوص
ومقارنتها بنسختنا v1.8.2 على فرع `master` وبأرقام KDP المنشورة.

## الخلاصة لصلاح (بلغة بسيطة)

أول مفاجأة: نسخة المساعد التاني مش برنامج غريب من الصفر. دي نسختنا الأولى
v1.0 نفسها (الأدوات السبع الأصلية: مراجعة الداخلي، مراجعة الغلاف، حاسبة
الغلاف، تكلفة الطباعة والربح، فحص البيانات، إصلاح الـ bleed، قالب الغلاف)،
وعليها 18 إصلاح صغير عملهم المساعد في يوم واحد (8 ديسمبر) ودمجهم واحد ورا
التاني. مفيش فيها بناء كتب ولا ألغاز ولا واجهة عربية ولا صفحة وعد — دي
حاجات نسختنا إحنا بس.

والمفاجأة التانية أهم: **بعض إصلاحاته صح ونسختنا إحنا فيها الغلط.** هو
راجع أرقام أمازون الرسمية ولقى عندنا أخطاء حقيقية في حساب عرض كعب الكتاب
الملون وفي تكلفة الطباعة، وصلحها عنده. دي مش منافسة، دي هدية: ناخد
الإصلاحات الصح ونركبها في نسختنا، ونسيب الباقي.

ملحوظة: الأدوات اللي اتشافت لحظة على الموقع بأسماء زي "Manuscript Health
Check" و"A+ Content Builder" و"Keyword Research Helper" و"KDP Category
Finder" **مش موجودة في الكود أصلًا** — لا شغالة ولا حتى واجهة فاضية. اللي في
الكود فعلًا هو الأدوات السبع الأصلية بس.

## إيه اللي ناخده (مرتب بالأهمية)

### 1) تصحيح عرض الكعب للكتب الملونة — عاجل
نسختنا بتحسب كعب الكتاب الملون العادي (standard color) برقم الكتب الملونة
الفاخرة (premium). الرقم الصح من أمازون: الملون العادي زي الأبيض بالظبط،
والفاخر بس هو الأسمك. معنى كده إن أغلفتنا للكتب الملونة العادية أعرض من
اللازم بحوالي ربع مللي في كتاب 110 صفحة، وبتزيد مع عدد الصفحات. هو صلحها
وعمل اختيار "نوع اللون" (عادي/فاخر) ورفض تركيبة اللون على ورق كريمي لأن
أمازون ما بيقدمهاش. **ناخدها فورًا** — دي بتمس الأغلفة اللي بنولدها فعلًا.

### 2) تصحيح تكلفة الطباعة والربح
حسابنا الحالي تقريبي وغلط في حالات كتير: كتاب أسود مقاس عادي، وكتاب ملون
مقاس عادي (بنحسبه بسعر المقاس الكبير)، والكتب القصيرة اللي أمازون بيحسبها
بسعر ثابت. حسابه هو مطابق لجدول أمازون الرسمي تقريبًا بالكامل (اتأكدت من
صفحة أمازون نفسها). عنده غلطة صغيرة واحدة: الكتاب الأسود القصير مقاس عادي
سعره الثابت 2.30 دولار وهو ما حطهاش، فبيطلع أقل من الحقيقي. ناخد حسابه
ونصلح الغلطة دي، ونزود اختيار اللون الفاخر اللي هو ما عملوش في الربح.

### 3) حدود عدد الصفحات حسب المقاس والحبر
نسختنا بتقول "24 لـ 828 صفحة" وخلاص. الحقيقة إن كتاب 8.5×11 أسود بيقف عند
590 صفحة، والملون العادي بيبدأ من 72 صفحة وبيقف عند 600، وكل مقاس له
حدوده. هو حط الجدول كله وبيفحصه في مراجعة الداخلي. ناخده — بيمنع رفض
متأخر بعد ما الكتاب يخلص.

### 4) تحسينات فحص الداخلي والغلاف (تقليل الإنذارات الكاذبة)
- قياس الهوامش على الحبر الفعلي مش على صندوق الصورة: صورة بخلفية بيضا
  كانت بتفشل عندنا وهي سليمة.
- فحص الغلاف بيبص على النصوص بس: صورة خلفية كاملة ما بقتش تتقال عليها
  "نص عدى خط الكعب".
- منطقة الباركود مش لازم تبقى بيضا: أمازون بيطبع الباركود فوق أي خلفية،
  المهم مفيش نص. نسختنا بترفض الخلفية الملونة غلط.
- نص الكعب بيتم اكتشافه من الملف فعلًا، بدل ما نسختنا تفترض إنه موجود
  وتفشل كتب قصيرة مفيهاش نص كعب أصلًا.
- دقة قياس المقاس: عُشر نقطة بدل نقطة كاملة، فالغلط الصغير ما يعديش.
- الخط الصغير والصورة الأقل من 300 DPI بقوا تحذير مش فشل، لأن أمازون
  بيوصي بيهم مش بيفرضهم. نسختنا بتفشل الكتاب عليهم.
- تدقيق الـ bleed ما بيقعش لو الملف أصلًا من غير bleed، بيقولك بجملة
  واضحة. ونسختنا فيها فحص "شريط الكعب أبيض" عمره ما بيشتغل فعليًا
  (بيفحص منطقة عرضها صفر) ومع ذلك التقرير بيقول إنه اتفحص — هو شاله
  وخلى التقرير صادق في اللي فحصه فعلًا.

### 5) فحص محتوى البيانات (العنوان والوصف والكلمات)
نسختنا بتفحص الأطوال والأعداد بس. هو زود فحص المحتوى اللي أمازون بيرفض
عليه: اقتباسات آراء في الوصف، طلب تقييم، أسعار وعروض، إيميل وتليفون،
إيموجي، وكلمة "الأكثر مبيعًا" في العنوان. ناخده مع تخفيف بسيط: كلمة
"free" لوحدها ممكن تبقى بريئة في وصف كتاب ألغاز، فتخليها تحذير مش فشل.

### 6) إصلاح الـ bleed يرفض الكتب اللي فيها نص حقيقي
أداة إصلاح الـ bleed بتحول كل صفحة لصورة. لو الكتاب فيه نص حقيقي، النص
هيطلع أبهت ويفقد كونه نص. هو خلاها ترفض وتشرح السبب بدل ما تبوظ الكتاب
في صمت. ناخدها.

### 7) قالب الغلاف: خط مضمّن ونص كعب محسوب
قالب الغلاف عندنا بيستخدم خطوط مش مضمّنة في الملف (أمازون بيطلب تضمين
الخطوط)، ونص الكعب بحجم ثابت ممكن يعدي خطوط الطي. هو ضمّن خط DejaVu
(رخصته تسمح بالتوزيع وملف الرخصة موجود معاه) وحسب حجم نص الكعب من عرض
الكعب نفسه، واتأكد باختبار إن القالب بيعدي فحص الغلاف بتاع البرنامج نفسه.
ناخد الفكرة والخط.

### 8) الاختبارات وملفات النشر
عنده 75 اختبار آلي بيغطوا الإصلاحات دي، وملف نشر جاهز لـ Render، وحد
لرفع الملفات بيتظبط من إعدادات الاستضافة. ناخد الاختبارات اللي تخص
الإصلاحات اللي هنركبها، ونثبّت إصدارات المكتبات زيه.

## إيه اللي ما ناخدوش
- البرنامج كله كبديل: 7 أدوات بس، من غير بناء كتب ولا ألغاز ولا عربي.
  نسختنا أوسع بكتير.
- واجهته وشكله: أبسط من عندنا ومفيهاش عربي.
- كلامه في الصفحة الرئيسية لسه بيقول الرقم القديم الغلط لعرض الكعب
  الملون، وملف النشر بتاعه فيه قائمة عيوب قديمة اتصلح بعضها بعد ما كتبها.
  ناخد الكود الصح، مش الكلام اللي حواليه.

## ملحوظات أمان وخصوصية
- مفيش أسرار أو مفاتيح في الكود، ومفيش اتصال بأي خدمة خارجية أو ذكاء
  اصطناعي. كل الشغل حسابات وفحص ملفات.
- الملفات **بتترفع على السيرفر** وبتتمسح بعد ساعة — مش بتشتغل على جهاز
  الزائر. أي كلام يقول "بيشتغل محليًا" مش حقيقي في الكود ده.
- مفيش تسجيل دخول ولا حد لعدد الطلبات: أي حد معاه اللينك يقدر يرفع ملف
  ويستهلك وقت المعالج. عشان كده حماية الباسوورد اللي صلاح حطها كانت
  صح، ولازم ترجع.
- رسائل الخطأ بتظهر للمستخدم زي ما هي من النظام أحيانًا — تجميل بسيط
  مطلوب عند التركيب عندنا.

## الحكم النهائي
المساعد التاني عمل شغل مراجعة محترم على أساسنا القديم: 18 إصلاح صغير،
أغلبها صح ومفيد، واتنين منها (الكعب الملون وتكلفة الطباعة) بيصلحوا أخطاء
حقيقية في نسختنا الحالية. الصح: نركّب إصلاحاته في v1.8.2 كإصدار صيانة،
ونفضل إحنا أصحاب النسخة الأوسع. وهو يفضل يراجع ويقترح على فرع لوحده،
والنشر يعدي علينا.

---

## Technical appendix

Scope: read-only review of `main` @ 586722f (34 blobs) vs local `master`
v1.8.2. Their code was not executed (execution-risk notice on the fetched
content); findings are from reading text and diffs. KDP figures spot-checked
against KDP's Paperback Printing Cost help page and spine-width sources.

What main actually is: our v1.0 base (7 tools, Flask, server-side) + 18
merged fix PRs (#1–#18, all 8 Dec 2026, branches `fix/*`, `test/suite-and-ci`).
No Manuscript Health Check / Book Description Generator / Category Finder /
Keyword Research Helper / A+ Content Builder anywhere in the tree — not even
as placeholders. No client-side JS tools, no external APIs, no AI calls, no
hardcoded category/keyword datasets. `content_verify.py` is byte-identical
to ours.

Per-tool verdicts (their 7 = our original 7):
- Review interior: ADOPT improvements (page-limit table by trim/ink/paper
  incl. standard-color 72–600 and 8.5x11 black cap 590; ink-box margin
  measurement via 72dpi render; text boxes always margin-checked even on
  bleed pages; 0.1pt page-size tolerance; font<7pt and DPI<300 downgraded
  FAIL→WARN; bleed audit guards trim-sized input instead of IndexError;
  gutter-white strip check removed — in ours the strip is zero-width on both
  parities so it never fires yet the report claims a gutter audit).
  Caveat: `check_interior` doesn't take `color_mode`, so premium-color books
  get standard-color limits (72–600) — fix when porting.
- Review cover: ADOPT (0.1pt tolerance with measured-vs-expected message;
  spine text detected from text layer, not assumed — ours FAILs any <80pp
  book when `spine_text=True` default; text-only boxes for fold/barcode/
  safe-zone so raster covers aren't judged as text; barcode area only needs
  to be text-free, tint allowed — ours requires mean-white ≥248; assumed
  110pp is announced as WARN; `color_mode` plumbed through).
  Caveat: raster-only covers still pass spine/safe-zone vacuously (he
  documents this in DEPLOY.md).
- Cover calculator: ADOPT (standard color spine 0.002252"/page, premium
  0.002347 — verified correct; ours uses 0.002347 for all color, so our
  standard-color covers are ~0.0105" too wide at 110pp, growing with pages;
  color-on-cream/groundwood refused with a sentence; page count required,
  no silent 110 default).
- Printing cost & royalty: ADOPT with one fix (formulas match KDP US table:
  black large flat $2.84 ≤110pp then $1+$0.017; black regular $1+$0.012;
  standard color $1+$0.0255 regular / $0.0402 large — ours is $0.85+$0.012/
  $0.018 black and large-trim color rate for every trim). His bug: black
  regular ≤110pp flat $2.30 missing (24pp book prices $1.29 vs real $2.30).
  Neither version prices premium color royalty ($3.60/$4.20 flat ≤40pp,
  then $1+$0.065/$0.08) — add when porting.
- Metadata checker: ADOPT content rules (testimonial quotes, review
  requests, promo/price/email/phone/emoji in description; rank/promo/emoji
  in title+keywords) on top of identical length/count checks. Soften
  bare "free"/"price" hits to WARN to avoid false FAILs.
- Fix bleed: ADOPT text-layer refusal (raises with explanation if any page
  has extractable text) + route-level 24-page minimum. Core v5 rasterise
  unchanged from ours.
- Cover template: ADOPT embedded DejaVu Sans/Bold (Bitstream Vera licence,
  LICENSE-DejaVu.txt shipped; ~1.46MB) instead of non-embedded Helvetica,
  spine-text size derived from spine width with 0.0625" clearances and
  length truncation, ≥80pp gate; test asserts template passes own
  check_cover and embeds font. Our designed covers (Genre Pop etc.) remain
  far ahead; this is about the blank skeleton only.

Repo/process notes: 75 pytest tests (tests/ + conftest + pytest.ini),
requirements pinned (flask 3.1.3, pymupdf 1.28.2, reportlab 3.6.8 — older
than our local 5.1.2, pillow 12.3.0, numpy 2.2.6, gunicorn 27.0.1),
render.yaml Blueprint (1 worker/4 threads, timeout 300, health check),
DEPLOY.md handoff with smoke tests (partly stale: lists gaps later fixed),
KDP_MAX_UPLOAD_MB env cap. No CI workflow despite branch name
`test/suite-and-ci`. Index template still claims colour spine 0.002347"/page
(stale copy). Footer: files deleted after one hour — uploads are
server-side; any "runs locally in your browser" claim is false for this code.

Security: no secrets in tree; Jinja autoescaping on (no `|safe`); uploads
extension-checked + secure_filename + uuid token, hourly cleanup on
request; download by 48-bit token prefix. Gaps: no auth/rate limiting
(documented), 200MB default cap, raw exception strings shown to users,
PDF-parser exposure inherent. Licensing: DejaVu fine with notice; rest is
our own base code.

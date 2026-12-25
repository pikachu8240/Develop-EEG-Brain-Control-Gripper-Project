"""Nabd, the assistant of the application. Works without internet: a small text classifier (character groups + softmax regression) finds what
the user wants; the answers are fixed texts written for this project, so it never invents an answer. Train again:  python -m eegbio.assistant
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np

MODEL = Path(__file__).resolve().parents[1] / "models" / "assistant.npz"
NAME = {"en": "Nabd", "ar": "نبض"}

# intent: (example sentences, English answer, Arabic answer, buttons to show next)
# An answer of a command is said by the application itself after the command was carried out.
INTENTS = {
    "case1": ("case 1|first case|open case one|the exoskeleton|i want the exoskeleton|hand exoskeleton please|hero glove|weak hand|الحالة الاولى|الكيس الاولى|عايز الكيس الاولى|افتح الحالة الاولى|الهيكل الخارجي|عايز الجوانتي|اليد الضعيفة|كيس 1|الاولى|كيس وان|i want case one|start with case 1|choose the first case|the glove|open the exoskeleton|exoskeleton|خش على الاولى|اختار الحالة الاولى|عايز اشتغل على الهيكل الخارجي|الحالة رقم 1|اول كيس|الكيس وان|جوانتي",
              "I opened Case 1, the hand exoskeleton. Which board do you have?", "فتحت الحالة الأولى، الهيكل الخارجي لليد. معاك بوردة إيه؟", ("esp32", "uno", "mega", "more_boards", "no_board")),
    "case2": ("case 2|second case|open case two|the prosthetic hand|i want the prosthesis|prosthetic hand please|amputation|الحالة التانية|الكيس التانية|عايز الكيس التانيه|افتح الحالة الثانية|اليد الصناعية|الطرف الصناعي|بتر|كيس 2|التانية|كيس تو|i want case two|start with case 2|choose the second case|artificial hand|open the prosthesis|prosthesis|خش على التانية|اختار الحالة التانية|عايز اشتغل على اليد الصناعية|الحالة رقم 2|تاني كيس|الكيس تو|طرف صناعي",
              "I opened Case 2, the prosthetic hand. Which board do you have?", "فتحت الحالة التانية، اليد الصناعية. معاك بوردة إيه؟", ("esp32", "uno", "mega", "more_boards", "no_board")),
    "no_board": ("i have no board|without a board|no microcontroller|just simulation|try without hardware|معنديش بوردة|من غير بوردة|مفيش ميكروكنترولر|محاكاة بس|عايز اجرب من غير اردوينو|i do not have a board|there is no arduino with me|only on the computer|simulate it|مش معايا بوردة|ماعنديش اردوينو|على الكمبيوتر بس|من غير اجهزة|بدون ميكروكنترولر|محاكاة",
                 "No problem, you can try everything without a board. Press Demo and the hand moves by itself.", "ولا يهمك، تقدر تجرب كل حاجة من غير بوردة. دوس على عرض والإيد هتتحرك لوحدها.", ("demo", "sig_eeg", "sig_emg")),
    "more_boards": ("other boards|show more boards|which boards are supported|which microcontrollers work|supported boards|what boards can i use|بوردات تانية|ايه البوردات اللي بتشتغل|انواع الميكروكنترولر|بيدعم ايه من البوردات|ينفع اي بوردة|الميكروكنترولات المدعومة|list of boards|do you support stm32|is my board supported|other microcontrollers|عندي بوردة تانية|بوردة غير دي|ايه الاجهزة المدعومة|هل بيدعم stm32|قايمة البوردات|ميكروكنترولر تاني",
                    "Built in: ESP32, ESP32-S2, S3, C3, ESP8266, Arduino Uno, Nano, Mega, Leonardo, Micro, Raspberry Pi Pico and Pico 2. The ESP32 and the Mega drive the motors of both cases. Every other board needs one upload from the Arduino IDE.",
                    "موجود جوه البرنامج: ESP32 و ESP32-S2 و S3 و C3 و ESP8266 و Arduino Uno و Nano و Mega و Leonardo و Micro و Raspberry Pi Pico و Pico 2. الـ ESP32 والـ Mega بيشغلوا مواتير الحالتين. أي بوردة تانية محتاجة ترفع عليها ملف واحد من Arduino IDE.",
                    ("esp8266", "esp32s3", "nano", "leonardo", "pico")),
    "start": ("start|begin|run it|start the run|go|play|ابدأ|ابدا التجربة|شغل|يلا ابدا|شغل البرنامج|شغل اليد|ستارت|please start|start now|start the experiment|launch the run|run the hand|ابدأ دلوقتي|شغل التجربة|عايز ابدأ|دوس ابدأ|يلا بينا", "The run has started.", "التجربة بدأت.", ("stop", "pdf", "faster")),
    "stop": ("stop|stop the run|end the run|finish|halt it|وقف|وقف التجربة|اقفل التجربة|خلاص وقف|ستوب|انهي التجربة|please stop|stop now|end it|stop the hand|وقف دلوقتي|وقف اليد|كفاية|عايز اوقف|دوس وقف|وقف التشغيل", "Stopped. The hand opens and the run is stored.", "وقفت. الإيد بتفتح والتجربة اتحفظت.", ("pdf", "export_all", "start")),
    "pause": ("pause|wait a moment|hold on|freeze|ايقاف مؤقت|استنى|وقف مؤقت|ثانية واحدة|pause the run|pause please|stop for a moment|وقف شوية|اوقف مؤقتا|استنى شوية", "Paused. Press Resume to go on.", "وقفت مؤقتًا. اضغط كمل عشان تكمل.", ("resume", "stop")),
    "resume": ("resume|continue|go on|keep going|كمل|استمر|كمل التجربة|ريزوم|resume the run|continue please|carry on|كمل تاني|ارجع كمل|كمل من مكانك", "The run goes on.", "التجربة كملت.", ("stop",)),
    "reset": ("reset|start over|clear the plots|from the beginning|من الاول|ريست|امسح الرسومات|ابدا من جديد|صفر البرنامج|clear everything|restart the run|reset the program|امسح كل حاجة|رجع كل حاجة للاول|اعادة ضبط", "Everything is back at the beginning.", "رجعنا من الأول.", ("start", "demo")),
    "demo": ("demo|show me a demo|run by itself|automatic demonstration|show me how it works live|عرض|شغل العرض|شغل الديمو|وريني عرض|عرض تلقائي|يشتغل لوحده|start the demo|play the demo|auto demo|show the demonstration|شغلي العرض|عايز اشوف عرض|عرض سريع|ديمو", "The demo is running. It takes about 30 seconds.", "العرض شغال، حوالي 30 ثانية.", ("stop", "how_app")),
    "estop": ("emergency|emergency stop|e-stop|danger|stop everything now|طوارئ|ايقاف طوارئ|خطر|وقف كل حاجة|الحقني|emergency now|help it is dangerous|open the hand immediately|اوقف فورا|طوارئ بسرعة|افتح الايد حالا", "E-STOP is on, the hand opens. Press the red button to release it.", "الطوارئ اشتغلت والإيد بتفتح. اضغط الزرار الأحمر عشان تلغيها.", ("safety",)),
    "pdf": ("pdf|make a pdf report|save the report|export pdf|print the report|تقرير|اعمل تقرير pdf|صدر بي دي اف|احفظ التقرير|طلع تقرير|create the report|i need a pdf|give me the report|make the report|طلع التقرير|عايز التقرير|اطبع تقرير|بي دي اف|تقرير التجربة", "I am opening the PDF report.", "بجهز تقرير الـ PDF.", ("export_all", "folder")),
    "export_all": ("export everything|export all|save all files|excel csv and pdf|صدر الكل|تصدير الكل|احفظ كل الملفات|صدر اكسل|طلع النتائج كلها|save the results|export the data|excel file|csv file|صدر النتائج|احفظ النتائج|عايز ملف اكسل|طلع csv|صدر كل حاجة", "I am exporting all files.", "بصدر كل الملفات.", ("folder",)),
    "folder": ("open the folder|where are my files|where is the export|show exported files|افتح الفولدر|فين الملفات|فين التصدير|الملفات اتحفظت فين|مكان الاكسبورت|where did the export go|open exports|show me the files|location of the files|الملفات راحت فين|افتح فولدر التصدير|مش لاقي الملفات|وريني الفولدر", "This is the folder Exports of the program.", "ده فولدر Exports بتاع البرنامج.", ("pdf",)),
    "faster": ("faster|increase the speed|speed up|make the hand faster|more speed|اسرع|زود السرعة|سرع الايد|خليها اسرع|عايز سرعة اعلى|make it faster|higher speed|raise the speed|quick|set the speed to 110|زود سرعة الايد|اسرع شوية|سرعة اكبر|زودها|عايزها اسرع", "The hand is faster now: {speed} %.", "الإيد بقت أسرع: {speed} %.", ("faster", "slower", "stronger")),
    "slower": ("slower|decrease the speed|slow down|make the hand slower|less speed|ابطأ|قلل السرعة|هدي الايد|خليها ابطا|السرعة عالية|make it slower|lower speed|reduce the speed|slowly please|set the speed to 50|قلل سرعة الايد|ابطا شوية|سرعة اقل|عايزها ابطا|براحة في الحركة", "The hand is slower now: {speed} %.", "الإيد بقت أبطأ: {speed} %.", ("slower", "faster")),
    "stronger": ("stronger|more force|increase the load|grip harder|carry more weight|raise the force limit|اقوى|زود القوة|زود اللود|خليه يشيل اكتر|يمسك اجمد|زود الحمل|increase the force|more grip|lift a heavier object|stronger grip please|set the force to 100|زود قوة القبضة|عايزها تشيل وزن اكبر|تقفل اقوى|زود الضغط|شيل حاجة تقيلة|زود الوزن", "The force limit is {force} %. 100 % is the highest safe value of this hand.", "حد القوة بقى {force} %. الـ 100 % هو أعلى حد آمن للإيد دي.", ("weaker", "faster")),
    "weaker": ("weaker|less force|softer grip|reduce the load|gentle|اضعف|قلل القوة|مسكة اخف|قلل الحمل|بالراحة|decrease the force|lower force|less grip|hold an egg|set the force to 40|قلل قوة القبضة|تقفل اخف|قلل الضغط|يمسك بيضة|وزن اقل", "The force limit is {force} %.", "حد القوة بقى {force} %.", ("stronger", "slower")),
    "tune": ("set it for me|automatic settings|tune for my muscle|ai settings|calibrate for me|adjust the parameters automatically|اظبطها لوحدك|ظبط الاعدادات ليا|ظبط البارامترز|معايرة تلقائية|خلي الذكاء الاصطناعي يظبط|ظبط على عضلتي|calibrate my muscle|let the ai choose|personalize|find my settings|auto tune|ظبطلي الاعدادات|ظبطها ليا|خلي الـ ai يظبطها|ظبط اوتوماتيك|عاير عضلتي|اظبط الاعدادات على ايدي",
             "Relax for 5 seconds, then contract for 5 seconds. The AI then chooses your settings.", "ارخي عضلتك 5 ثواني وبعدها شد 5 ثواني، والـ AI هيختار إعداداتك.", ("ai", "start")),
    "defaults": ("default settings|reset the settings|original parameters|رجع الاعدادات|الاعدادات الاصلية|الاعدادات الافتراضية|restore defaults|back to the original settings|factory settings|ارجع للاعدادات الاصلية|الغي التعديلات|اعدادات المصنع", "The default settings are back.", "رجعت الإعدادات الأصلية.", ("tune",)),
    "sig_eeg": ("use eeg|control with the brain|brain signal|switch to eeg|استخدم eeg|تحكم بالمخ|اشارة المخ|شغل الاي اي جي|حول على eeg|i want eeg|only eeg|eeg mode|control by thinking|عايز eeg|ال eeg بس|عايز اتحكم بالمخ|شغل اشارة المخ", "The control signal is EEG.", "إشارة التحكم بقت EEG.", ("start", "how_eeg")),
    "sig_emg": ("use emg|control with the muscle|muscle signal|switch to emg|استخدم emg|تحكم بالعضلة|اشارة العضلة|شغل الاي ام جي|حول على emg|i want emg|only emg|emg mode|control by contraction|عايز emg|ال emg بس|عايز اتحكم بالعضلة|شغل اشارة العضلة", "The control signal is EMG.", "إشارة التحكم بقت EMG.", ("start", "how_emg", "tune")),
    "sig_both": ("use both signals|eeg and emg together|brain and muscle|الاتنين مع بعض|eeg و emg مع بعض|المخ والعضلة|استخدم الاشارتين|both signals please|combine eeg and emg|use the two signals|شغل الاتنين|عايز الاتنين سوا|ادمج الاشارتين|المخ مع العضلة سوا", "EEG and EMG work together now.", "الـ EEG والـ EMG شغالين مع بعض.", ("start", "how_both")),
    "present": ("presentation mode|full screen|big screen|وضع المناقشة|شاشة كاملة|كبر الشاشة|show it on the projector|present it|fullscreen|شاشة العرض للدكتور|كبرها للمناقشة|بروجكتور", "Presentation mode. F11 closes it.", "وضع المناقشة. F11 بيقفله.", ()),
    "boards": ("open the boards page|connect a board|board settings|صفحة البوردات|افتح البوردات|عايز اوصل بوردة|اوصل الميكروكنترولر|i want to connect my board|go to boards|board page|وصل البوردة|عايز اشبك البوردة|روح للبوردات|صفحة الميكروكنترولر", "This is the page Boards. Choose the board, then plug in the USB cable.", "دي صفحة البوردات. اختار البوردة وبعدين وصل كابل الـ USB.", ("esp32", "uno", "more_boards", "not_found")),
    "arabic": ("arabic|speak arabic|change the language to arabic|عربي|بالعربي|غير اللغة عربي|switch to arabic|كلمني عربي|حول عربي|خليه عربي", "تمام، بقينا عربي.", "تمام، بقينا عربي.", ()),
    "english": ("english|speak english|change the language to english|انجليزي|بالانجليزي|غير اللغة انجليزي|switch to english|كلمني انجليزي|حول انجليزي|خليه انجليزي", "Done, the program is in English.", "Done, the program is in English.", ()),
    "how_app": ("how does the program work|explain the application|what does this program do|help me|how do i use it|i do not know how to use it|البرنامج بيشتغل ازاي|اشرح لي البرنامج|البرنامج بيعمل ايه|مش عارف استخدمه|ساعدني|استخدمه ازاي|شرح|give me an overview|how to use this app|guide me|what should i do first|اعمل ايه الاول|ازاي اشتغل عليه|عرفني على البرنامج|دلني|ابدا منين|الابليكيشن بيشتغل ازاي|خطوات الاستخدام",
                "1. Choose the case. 2. Choose the signal: EEG, EMG or both. 3. Plug in a board, or use the simulation. 4. Press Start: the program turns the signal into close or open, checks it for safety and moves the hand. 5. Press Stop and export the report.",
                "1. اختار الحالة. 2. اختار الإشارة: EEG أو EMG أو الاتنين. 3. وصل بوردة أو استخدم المحاكاة. 4. اضغط ابدأ: البرنامج بيحول الإشارة لقفل أو فتح، ويراجعها للأمان، ويحرك الإيد. 5. اضغط وقف وصدر التقرير.", ("how_case1", "how_case2", "demo", "safety")),
    "how_case1": ("how does case 1 work|explain the exoskeleton|tell me about the exoskeleton|الحالة الاولى بتشتغل ازاي|اشرح الكيس الاولى|اشرح الهيكل الخارجي|شرح الحالة الاولى|what is case 1|describe the first case|what does the exoskeleton do|hero exoskeleton explanation|يعني ايه الحالة الاولى|الهيكل الخارجي بيعمل ايه|فكرة الحالة الاولى|الجوانتي بيشتغل ازاي",
                  "1. EEG or EMG says close or open. 2. Three actuators push and pull cables on the back of the fingers. 3. At the touch the hand brakes, and the force of every finger stays below 3 N. It helps a hand that is weak, for example after a stroke. Based on the open HERO design of Araujo et al.",
                  "1. الـ EEG أو الـ EMG بيقول اقفل أو افتح. 2. تلات مواتير بتزق وتشد كابلات على ضهر الصوابع. 3. عند اللمس الإيد بتهدي، وقوة كل صباع بتفضل تحت 3 نيوتن. بيساعد الإيد الضعيفة، مثلًا بعد جلطة. مبني على تصميم HERO المفتوح من Araujo وآخرين.", ("case1", "how_eeg", "faster", "safety")),
    "how_case2": ("how does case 2 work|explain the prosthetic hand|tell me about the prosthesis|الحالة التانية بتشتغل ازاي|اشرح الكيس التانية|اشرح اليد الصناعية|شرح الحالة الثانية|what is case 2|describe the second case|what does the prosthetic hand do|يعني ايه الحالة التانية|اليد الصناعية بتعمل ايه|فكرة الحالة التانية|اليد الصناعية بتشتغل ازاي",
                  "1. EMG of the forearm or EEG says close or open. 2. Five linear actuators, one for each finger, and a servo for the thumb move the hand. 3. The force of every finger stays below 7 N. It replaces a hand after an amputation of the forearm.",
                  "1. الـ EMG من الساعد أو الـ EEG بيقول اقفل أو افتح. 2. خمس مواتير خطية، واحد لكل صباع، وسيرفو للإبهام. 3. قوة كل صباع بتفضل تحت 7 نيوتن. بديل للإيد بعد بتر الساعد.", ("case2", "how_emg", "stronger", "safety")),
    "how_eeg": ("how does eeg work|what is eeg|explain the brain signal|where do i put the eeg electrodes|eeg electrodes|ايه هو الاي اي جي|الاي جي بيشتغل ازاي|اشرح الـ eeg|احط اقطاب المخ فين|اعمل الاي جي ازاي|explain eeg|how do you read the brain|which electrodes for eeg|eeg circuit|اشرح ال eeg|ازاي بتقرا المخ|دايرة ال eeg|اقطاب ال eeg|جزء المخ بيشتغل ازاي",
                "Two electrodes on the forehead and one behind the ear go to the amplifier (AD620, TL072) and the converter. The program takes 3 s of signal, computes 13 numbers, and a Random Forest says Relaxed, Focused or Sleepy. Focused closes the hand. Use a battery for the circuit.",
                "قطبين على الجبهة وقطب ورا الودن بيروحوا للمكبر (AD620 و TL072) وبعده المحول. البرنامج بياخد 3 ثواني من الإشارة، يحسب 13 رقم، والـ Random Forest يقول مسترخي أو مركز أو نعسان. مركز يعني اقفل الإيد. شغل الدايرة ببطارية.", ("sig_eeg", "how_emg", "accuracy")),
    "how_emg": ("how does emg work|what is emg|explain the muscle signal|where do i put the emg sensor|myoware|ايه هو الاي ام جي|الاي ام جي بيشتغل ازاي|اشرح الـ emg|احط حساس العضلة فين|ماي وير|explain emg|how do you read the muscle|which sensor for emg|emg sensor position|اشرح ال emg|ازاي بتقرا العضلة|حساس ال emg|جزء العضلة بيشتغل ازاي",
                "A MyoWare 2.0 sensor on the palm side of the forearm measures how strongly the muscle contracts. Above the first threshold the hand closes, below the second it opens. A stronger contraction gives a stronger grip.",
                "حساس MyoWare 2.0 على باطن الساعد بيقيس شدة انقباض العضلة. فوق الحد الأول الإيد بتقفل، وتحت الحد التاني بتفتح. كل ما تشد أكتر المسكة بتبقى أقوى.", ("sig_emg", "tune", "how_eeg")),
    "how_both": ("how do eeg and emg work together|explain the fusion|why two signals|الاتنين بيشتغلوا مع بعض ازاي|اشرح دمج الاشارتين|ليه اشارتين|why do you use both signals|benefit of eeg with emg|sensor fusion|فايدة الاشارتين|ليه بتستخدموا الاتنين|دمج eeg و emg",
                 "The muscle starts the grasp because it is fast. The EEG keeps it when the muscle gets tired. Losing one signal does not close the hand.", "العضلة بتبدأ المسكة لأنها أسرع، والـ EEG بيكملها لما العضلة تتعب. لو إشارة وقعت الإيد مش بتقفل لوحدها.", ("sig_both", "safety")),
    "how_board": ("how do i connect the esp32|do i have to write code|which code does the board need|how to prepare the board|does it start by itself when i plug it in|اوصل الاي اس بي ازاي|لازم اكتب كود|البوردة محتاجة كود ايه|اجهز البوردة ازاي|بيقرا على طول لما اوصل الاردوينو|كود الاردوينو|how to connect the board|how to connect arduino|is programming needed|do i need the arduino ide|how to install the code|ازاي اوصل البوردة|ازاي انزل الكود|محتاج arduino ide|هكتب كود|البوردة بتشتغل لوحدها|لازم اعمل ايه عشان البوردة تشتغل",
                  "You do not write code. Choose the case and the board, plug in the USB cable, and the program installs its own code on the board (first time 10 to 40 s). Then the sign at the top becomes green: Connected. Next time it starts at once.",
                  "مش هتكتب كود خالص. اختار الحالة والبوردة ووصل كابل الـ USB، والبرنامج بينزل الكود بتاعه عليها لوحده (أول مرة من 10 لـ 40 ثانية). بعدها العلامة اللي فوق تبقى خضرا: Connected. المرة الجاية بيشتغل على طول.", ("boards", "more_boards", "not_found")),
    "not_found": ("the board is not found|no port|it does not connect|windows does not see my board|disconnected|البوردة مش ظاهرة|مش بيوصل|الكمبيوتر مش شايف البوردة|مش بيقرا البوردة|disconnected ليه|البورد مش شغالة|board not detected|connection problem|the port is missing|cannot connect to the board|it says disconnected|مش لاقي البوردة|البوردة مش متوصلة|مشكلة في التوصيل|الكابل مش شغال|مش بيتعرف على البوردة|البوردة مش بتتقرا",
                  "1. Use a USB cable with data lines, not a charging cable. 2. Close the Arduino IDE and its Serial Monitor. 3. Install the driver of the USB chip: CH340 or CP2102. 4. ESP32: hold BOOT while the installation starts. 5. Pico: hold BOOTSEL while you plug it in.",
                  "1. استخدم كابل USB بينقل داتا مش شحن بس. 2. اقفل Arduino IDE والـ Serial Monitor. 3. نزل تعريف شريحة الـ USB: CH340 أو CP2102. 4. في الـ ESP32 دوس على BOOT وقت بداية التثبيت. 5. في الـ Pico دوس على BOOTSEL وانت بتوصلها.", ("boards", "no_board")),
    "motors": ("how do i calibrate the motors|the motors do not move|motor wiring|connect the motors|اعاير المواتير ازاي|المواتير مش بتتحرك|توصيل المواتير|الموتور واقف|motors not moving|how to connect the motors|calibrate motors|the actuator is not working|معايرة المواتير|المواتير واقفة|ازاي اوصل المواتير|الماتور مش شغال",
               "The motors stay off until they are calibrated. On the page Boards: move each motor with jog, save the open and the closed position, then calibrate the force. Do the first test without a person. The wiring is in the folder 01_Hardware.",
               "المواتير بتفضل واقفة لحد ما تتعاير. من صفحة البوردات: حرك كل ماتور بأمر jog، احفظ وضع الفتح ووضع القفل، وبعدها عاير القوة. أول تجربة من غير شخص. التوصيل في فولدر 01_Hardware.", ("boards", "safety")),
    "safety": ("is it safe|safety|what are the risks|can it hurt the hand|battery risk|امان|هل هو امن|ايه المخاطر|ممكن يأذي الايد|خطر البطارية|نظام الامان|is it dangerous|safety features|risk management|iso 14971|can the battery explode|هل هو خطر|ادارة المخاطر|وسائل الامان|البطارية ممكن تنفجر|بيحمي المستخدم ازاي",
               "The hand opens at E-STOP, when a signal is lost, after 2.5 s without data and with a weak battery. The force of every finger is limited and broken sensors are found. The risk management file follows ISO 14971. It is a prototype and not a medical device.",
               "الإيد بتفتح مع الطوارئ، ولما الإشارة تقع، وبعد 2.5 ثانية من غير داتا، ومع البطارية الضعيفة. قوة كل صباع ليها حد، والحساس العطلان بيتكشف. ملف المخاطر ماشي على ISO 14971. ده نموذج أولي ومش جهاز طبي.", ("estop", "real")),
    "real": ("what is real and what is simulated|is it a real device|was it tested on patients|did you build it|ايه الحقيقي وايه المحاكاة|اتجرب على مرضى|ده جهاز حقيقي|اتصنع فعلا|is it a medical device|is this only a simulation|real or simulated|has it been built|هل ده جهاز طبي|ده محاكاة ولا حقيقي|اتجرب على حد|اتعمل بجد",
             "The EEG circuit and its recordings are real. The hands, the motors and the EMG without a sensor are simulated. The boards were tested with emulators. There was no test on patients.",
             "دايرة الـ EEG وتسجيلاتها حقيقية. الإيدين والمواتير والـ EMG من غير حساس محاكاة. البوردات اتجربت على محاكيات. مفيش تجربة على مرضى.", ("safety", "accuracy")),
    "ai": ("what ai do you use|explain the ai model|how was the model trained|machine learning|الذكاء الاصطناعي بيعمل ايه|موديل الاي اي|اتدرب ازاي|اشرح الموديل|which model do you use|what is the neural network|random forest|how does the ai work|ايه الموديل المستخدم|الشبكة العصبية|الذكاء الاصطناعي بيشتغل ازاي|ازاي دربتوا الموديل",
           "Three small models, all inside the program: a Random Forest for the EEG state, a neural network that chooses the EMG settings of a person (trained on 12,000 simulated persons), and the text model that lets me understand you. Nothing goes to the internet.",
           "تلات موديلات صغيرة جوه البرنامج: Random Forest لحالة الـ EEG، وشبكة عصبية بتختار إعدادات الـ EMG لكل شخص (متدربة على 12,000 شخص بالمحاكاة)، وموديل النصوص اللي بيخليني أفهمك. مفيش حاجة بتطلع على النت.", ("tune", "accuracy")),
    "accuracy": ("how accurate is it|accuracy|results|how good is the model|الدقة كام|نتائج الموديل|دقيق قد ايه|what is the accuracy|how precise|error of the model|نسبة الدقة|الدقة قد ايه|نسبة الخطأ|دقة الموديل",
                 "The EEG labels are pseudo-labels, so the accuracy of the EEG model is not a clinical number. With the settings network the error for simulated persons fell from 12.6 % to 10.7 % of the time (confirmation time never below 0.16 s). The page Results shows all figures.",
                 "تصنيفات الـ EEG تقديرية، فدقة موديل الـ EEG مش رقم إكلينيكي. شبكة الإعدادات قللت الخطأ في الأشخاص المحاكاة من 12.6 % لـ 10.7 % من الوقت (وزمن التأكيد مش أقل من 0.16 ثانية). صفحة النتائج فيها كل الأشكال.", ("ai", "results")),
    "results": ("open the results|show the figures|matlab figures|opensim|show the charts|افتح النتائج|وريني الرسومات|اشكال الماتلاب|الاوبن سيم|صفحة النتائج|results page|show me the plots|show opensim results|وريني النتائج|عايز اشوف النتائج|رسومات opensim|رسومات matlab", "This is the page Results with the figures of MATLAB, OpenSim and the simulations.", "دي صفحة النتائج، فيها أشكال MATLAB و OpenSim والمحاكاة.", ("accuracy",)),
    "test_signal": ("what is the test signal|it says test signal|no sensor connected|يعني ايه اشارة اختبار|مكتوب اشارة اختبار|مفيش حساس متوصل|why does it say test signal|explain the test signal|is this my signal|ايه اشارة الاختبار|ليه مكتوب test signal|دي اشارتي ولا اختبار",
                    "No sensor is connected, so the board sends a built-in test signal and the motors stay off. Connect a sensor and press Read my sensor on the page Boards.", "مفيش حساس متوصل، فالبوردة بتبعت إشارة اختبار والمواتير واقفة. وصل الحساس واضغط اقرا الحساس بتاعي من صفحة البوردات.", ("how_eeg", "how_emg")),
    "team": ("who made this|who are the authors|which university|supervisor|مين عمل البرنامج|مين صاحب المشروع|جامعة ايه|المشرف مين|who are the students|project team|which course|اسم المشرف|الفريق مين|تبع كلية ايه|اسماء الفريق", "A project of the course Biomechatronics (MAM 433), Faculty of Engineering, Benha University. The page About has the names.", "مشروع مقرر Biomechatronics (MAM 433)، كلية الهندسة، جامعة بنها. الأسماء في صفحة عن المشروع.", ("how_app",)),
    "hello": ("hello|hi|good morning|hey there|اهلا|السلام عليكم|ازيك|صباح الخير|هاي|مرحبا|hi there|good evening|salam|اهلين|مساء الخير|سلام|ازيك عامل ايه", "Hi, I am Nabd, your assistant. Which device would you like to try? Press a button below, or just type your question.", "أهلًا بيك، أنا نبض، مساعدك. تحب تجرب أنهي جهاز؟ دوس على زرار من تحت أو اكتب سؤالك.", ("case1", "case2", "how_app")),
    "thanks": ("thanks|thank you|great|perfect|شكرا|تسلم|حلو جدا|ممتاز|الف شكر|thanks a lot|good job|awesome|شكرا جدا|تمام كده|الله ينور|برافو", "You are welcome.", "العفو، أنا موجود.", ("how_app",)),
    "you": ("who are you|what can you do|what is your name|are you a robot|انت مين|اسمك ايه|بتعرف تعمل ايه|تقدر تعمل ايه|introduce yourself|your name|what are you|مين انت|عرفني بنفسك|انت بتعمل ايه|ايه اللي تقدر تعمله",
            "I am Nabd, which means pulse. I open the cases, connect boards, change speed and force, start, stop and export, and I explain the project.", "أنا نبض. بفتح الحالات، وبوصل البوردات، وبغير السرعة والقوة، وببدأ وبوقف وبصدر، وبشرح المشروع.", ("case1", "case2", "how_app")),
    "unknown": ("what is the weather|tell me a joke|who won the match|how much is the dollar|book a flight|cook pasta|write a poem|play music|the capital of france|الجو عامل ايه|احكيلي نكتة|مين كسب الماتش|الدولار بكام|احجز لي طيارة|اطبخ مكرونة|شغل اغنية|عاصمة فرنسا|حل الواجب|بحبك|asdf|لالالا|123|اشتري عربية|فيلم حلو|who is the president|what time is it|gold price|translate this word|solve this equation|write my homework|news today|recommend a restaurant|سعر الدهب|الساعة كام|مين الرئيس|اخبار النهارده|ترجم الكلمة دي|رشحلي مطعم|فين اقرب صيدلية|عايز انام|كلمني عن الكورة|qwerty|how old are you|do you love me",
                "I do not know that. I can help with these things:", "مش عارف دي. أقدر أساعدك في الحاجات دي:", ("how_app", "case1", "case2", "boards")),
}
# boards are found by their names
BOARD_WORDS = (("esp32s3", r"s\s*3"), ("esp32s2", r"s\s*2"), ("esp32c3", r"c\s*3"), ("esp8266", r"8266|nodemcu|node mcu|wemos|d1 mini"), ("esp32", r"esp|اي اس بي|ايه اس بي"), ("nano", r"nano|نانو"),
               ("mega", r"mega|ميجا"), ("leonardo", r"leonardo|micro\b|ليوناردو|مايكرو$"), ("uno", r"\buno|اونو|^(معايا |عندي )?(arduino|اردوينو)$"), ("pico2", r"pico\s*2|بيكو\s*2"), ("pico", r"pico|raspberry|بيكو|راسبيري"))
BUTTONS = {
    "case1": ("Case 1: exoskeleton", "الحالة الأولى: هيكل خارجي"), "case2": ("Case 2: prosthetic hand", "الحالة التانية: يد صناعية"), "no_board": ("Without a board", "من غير بوردة"), "more_boards": ("More boards", "بوردات تانية"),
    "start": ("Start", "ابدأ"), "stop": ("Stop", "وقف"), "pause": ("Pause", "إيقاف مؤقت"), "resume": ("Resume", "كمل"), "reset": ("Reset", "من الأول"), "demo": ("Demo", "عرض"), "estop": ("E-STOP", "طوارئ"),
    "pdf": ("PDF report", "تقرير PDF"), "export_all": ("Export all", "تصدير الكل"), "folder": ("Open the folder", "افتح الفولدر"), "faster": ("Faster", "أسرع"), "slower": ("Slower", "أبطأ"), "stronger": ("More force", "قوة أكتر"),
    "weaker": ("Less force", "قوة أقل"), "tune": ("AI: set it for me", "الـ AI يظبطها ليا"), "defaults": ("Default settings", "الإعدادات الأصلية"), "sig_eeg": ("Use EEG", "استخدم EEG"), "sig_emg": ("Use EMG", "استخدم EMG"),
    "sig_both": ("Use both", "استخدم الاتنين"), "boards": ("Page Boards", "صفحة البوردات"), "how_app": ("How does it work?", "البرنامج بيشتغل إزاي؟"), "how_case1": ("Explain Case 1", "اشرح الحالة الأولى"),
    "how_case2": ("Explain Case 2", "اشرح الحالة التانية"), "how_eeg": ("Explain EEG", "اشرح الـ EEG"), "how_emg": ("Explain EMG", "اشرح الـ EMG"), "how_both": ("Why two signals?", "ليه إشارتين؟"), "how_board": ("Connect a board", "أوصل بوردة إزاي؟"),
    "not_found": ("Board not found", "البوردة مش ظاهرة"), "safety": ("Is it safe?", "هل هو آمن؟"), "real": ("What is real?", "إيه الحقيقي؟"), "ai": ("Which AI?", "إيه الـ AI؟"), "accuracy": ("Accuracy", "الدقة"), "results": ("Results", "النتائج"),
    "esp32": ("ESP32", "ESP32"), "esp32s3": ("ESP32-S3", "ESP32-S3"), "esp8266": ("ESP8266", "ESP8266"), "uno": ("Arduino Uno", "Arduino Uno"), "nano": ("Arduino Nano", "Arduino Nano"), "mega": ("Arduino Mega", "Arduino Mega"),
    "leonardo": ("Leonardo / Micro", "Leonardo / Micro"), "pico": ("Pi Pico", "Pi Pico"),
}


def clean(text: str) -> str:
    """One spelling for every way of writing Arabic letters."""
    t = re.sub(r"[\u064b-\u0652\u0640]", "", text.lower())
    t = re.sub("[أإآ]", "ا", t).replace("ة", "ه").replace("ى", "ي").translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    return " ".join(re.sub(r"[^\w\s]", " ", t).split())


def grams(text: str) -> list:
    out = ["=" + w for w in text.split()]
    for w in text.split():
        w = f" {w} "
        out += [w[i:i + n] for n in (2, 3, 4) for i in range(len(w) - n + 1)]
    return out


class Assistant:
    def __init__(self, path: Path = MODEL) -> None:
        with np.load(path) as z:
            self.words = {w: i for i, w in enumerate(z["words"].tolist())}
            self.idf, self.w, self.b, self.names = z["idf"], z["w"].astype(float), z["b"], z["names"].tolist()
            self.quality = float(z["quality"])

    def vector(self, text: str) -> np.ndarray:
        x = np.zeros(len(self.words))
        for g in grams(clean(text)):
            if g in self.words:
                x[self.words[g]] += 1
        x = np.log1p(x) * self.idf
        return x / (np.linalg.norm(x) or 1.0)

    def understand(self, text: str) -> tuple:
        """(intent, certainty 0-1, number in the text or None). The name of a board is an intent of its own."""
        t = clean(text)
        n = re.search(r"(\d+)\s*(%|في الميه|percent)?", text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")))
        x = self.vector(text)
        z = x @ self.w + self.b
        p = np.exp(z - z.max())
        p /= p.sum()
        k = int(p.argmax())
        name, sure = self.names[k], float(p[k])
        if len(t.split()) <= 4 and not (name in ("how_board", "not_found", "more_boards", "boards") and sure > .5) or sure < .3:
            for board, pattern in BOARD_WORDS:
                if re.search(pattern, t) and not (board in ("esp32s3", "esp32s2", "esp32c3") and not re.search(r"esp|اس بي|^[sc]\s*\d$", t)):
                    return board, 1.0, None
        if n and re.search(r"speed|سرع", t):                          # "speed 60": the number decides, not the direction
            return "speed", 1.0, int(n[1])
        if n and re.search(r"force|قوه|ضغط|لود|حمل|load", t):
            return "force", 1.0, int(n[1])
        if sure < .18 or not x.any():
            name = "unknown"
        return name, sure, int(n[1]) if n else None


def answer(intent: str, lang: str = "en", **values) -> str:
    return INTENTS[intent][2 if lang == "ar" else 1].format(**values)


def train(path: Path = MODEL, seed: int = 3) -> dict:
    """Softmax regression on tf-idf. Quality = share of right intents for sentences that were left out (5 parts)."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold
    names = list(INTENTS)
    X_t, y = zip(*[(s, i) for i, n in enumerate(names) for s in [*INTENTS[n][0].split("|"), *BUTTONS.get(n, ())]])
    y = np.array(y)
    texts = [clean(s) for s in X_t]

    def fit(tr):
        words = sorted({g for k in tr for g in grams(texts[k])})
        at = {w: i for i, w in enumerate(words)}
        df = np.zeros(len(words))
        for k in tr:
            for g in set(grams(texts[k])):
                df[at[g]] += 1
        idf = np.log((1 + len(tr)) / (1 + df)) + 1

        def vec(t):
            x = np.zeros(len(words))
            for g in grams(t):
                if g in at:
                    x[at[g]] += 1
            x = np.log1p(x) * idf
            return x / (np.linalg.norm(x) or 1)
        return words, idf, vec, LogisticRegression(C=30, max_iter=400).fit(np.array([vec(texts[k]) for k in tr]), y[tr])

    good = 0
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=seed).split(texts, y):
        _, _, vec, m = fit(tr)
        good += int((m.predict(np.array([vec(texts[k]) for k in te])) == y[te]).sum())
    words, idf, _, m = fit(range(len(texts)))
    q = good / len(texts)
    np.savez_compressed(path, words=np.array(words), idf=idf, w=m.coef_.T.astype(np.float32), b=m.intercept_, names=np.array(names), quality=q)
    return {"sentences": len(texts), "intents": len(names), "right_on_new_sentences": q}


if __name__ == "__main__":
    print(train())

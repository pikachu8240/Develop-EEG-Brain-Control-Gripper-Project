"""Result figures of the project with their explanation: (file in 11_Results, English title, English text, Arabic title, Arabic text)."""

FIGURES = [
    ("01_Classification/00_classifier_evaluation_overview.png", "Classifier: overview",
     "Left: share of the windows of each reference state (rows) that the Random Forest gives to each state (columns). Right: how much each of the 13 features "
     "contributes. The test windows always come from recordings that were not used for training. The reference states are pseudo-labels (clusters), so the values "
     "show self-consistency and not a clinical accuracy.",
     "المصنف: نظرة عامة", "الشمال: نسبة نوافذ كل حالة اللي المصنف حطها في كل حالة. اليمين: أهمية كل خاصية من الـ 13. الاختبار على تسجيلات ما دخلتش في التدريب، والحالات المرجعية ناتجة من تجميع تلقائي مش قياس طبي."),
    ("01_Classification/01_confusion_matrix_random_forest.png", "Classifier: confusion matrix of the Random Forest",
     "2306 windows of 3 s, tested in five folds without mixing recordings. 148 of 150 Relaxed, 287 of 303 Focused and 1834 of 1853 Sleepy windows are recognised. "
     "The most important error for a hand is a wrong Focused, because it closes the hand: it happens in only 2 windows of 2003.",
     "المصنف: مصفوفة الالتباس", "2306 نافذة طول كل واحدة 3 ثواني. اتعرف على 148 من 150 مسترخي، و287 من 303 مركز، و1834 من 1853 نعسان. أهم خطأ هو تركيز غلط لأنه بيقفل الإيد، وحصل في نافذتين بس."),
    ("01_Classification/02_confusion_matrix_original_rule.png", "Classifier: the original voltage rule on the same windows",
     "The first version of the project compared the voltage with fixed thresholds. On the same windows it never finds Focused, and it calls 84.7 % of the Sleepy windows "
     "Relaxed. The voltage level depends on the electrode contact, so fixed thresholds do not transfer from one recording to the next.",
     "المصنف: قاعدة الجهد القديمة", "القاعدة القديمة بتقارن الجهد بحدود ثابتة. على نفس النوافذ ما لقتش حالة التركيز ولا مرة، لأن مستوى الجهد بيتغير مع تلامس القطب."),
    ("01_Classification/03_per_class_metrics.png", "Classifier: precision, recall and F1 of each state",
     "Precision is the share of correct decisions among all decisions for a state. Recall is the share of the windows of a state that are found. The lowest value is the "
     "precision of Relaxed, 0.89: this state has only 150 windows, and 17 Sleepy windows are added to it.",
     "المصنف: الدقة والاستدعاء لكل حالة", "أقل قيمة هي دقة حالة الاسترخاء 0.89، لأن عدد نوافذها 150 بس ودخل عليها 17 نافذة نعاس."),
    ("01_Classification/04_feature_importance.png", "Classifier: feature importance",
     "The relative power in the beta band, two Hjorth parameters and the engagement index beta / (alpha + theta) carry most of the information. All features are ratios or shapes, "
     "so they do not change when the gain of the amplifier changes.",
     "المصنف: أهمية الخصائص", "أهم الخصائص: قدرة نطاق بيتا النسبية، ومعاملات Hjorth، ومؤشر الانتباه. كلها نسب، فما بتتأثرش بتغيير تكبير الدايرة."),
    ("01_Classification/05_class_distribution.png", "Classifier: number of windows per state",
     "Left: 80 % of the windows belong to the Sleepy cluster. For this reason the training weights the classes, and the balanced accuracy is reported. Right: the engagement index "
     "separates Focused clearly from the other two states, while Relaxed and Sleepy overlap in this single index and need the other features.",
     "المصنف: عدد النوافذ لكل حالة", "80 % من النوافذ في مجموعة النعاس، فالتدريب بيوزن الحالات. مؤشر الانتباه بيفصل التركيز بوضوح عن الحالتين التانيين."),
    ("01_Classification/06_summary_table.png", "Classifier: summary",
     "The Random Forest reaches 98.4 % accuracy and 97.5 % balanced accuracy against the pseudo-labels. A program that always answers Sleepy would reach 80.4 % accuracy but only "
     "33.3 % balanced accuracy, so the balanced value is the fair one.",
     "المصنف: الملخص", "دقة 98.4 % ودقة متوازنة 97.5 % مقابل الحالات الناتجة من التجميع. القيمة المتوازنة هي العادلة لأن الحالات مش متساوية العدد."),
    ("02_Control/01_block_diagram.png", "Control: structure of both devices",
     "EEG gives a state every second and EMG gives a command every 10 ms. The supervisor joins them and checks the E-STOP, the watchdog and lost signals. Each actuator has its own PID "
     "for the position, and each finger has its own force limit. The control period is 5 ms.",
     "التحكم: المخطط العام", "الـ EEG بيدي حالة كل ثانية والـ EMG أمر كل 10 مللي ثانية. الـ Supervisor بيجمعهم ويراجع الأمان، وكل ماتور له PID وحد قوة لوحده."),
    ("02_Control/02_step_response.png", "Control: closing without an object",
     "The reference is a ramp, because the cables of Case 1 move at most 11 mm/s. Case 1 needs 4.04 s and Case 2 needs 0.54 s from 10 % to 90 % of the travel. There is no overshoot, and the "
     "final error is 0.29 mm and 0.03 mm.",
     "التحكم: القفل من غير جسم", "الحالة 1 بتاخد 4.04 ثانية والحالة 2 0.54 ثانية. مفيش تجاوز، والخطأ النهائي 0.29 مم و0.03 مم."),
    ("02_Control/03_gain_robustness.png", "Control: robustness to the PID gains",
     "All gains were multiplied by 0.25 to 2. The tracking error becomes larger with low gains, but the highest fingertip force stays below the limit in every run, because the force limit "
     "is separate from the position control.",
     "التحكم: التأثر بتغيير الـ PID", "كل القيم اتضربت من 0.25 لـ 2. خطأ التتبع بيزيد مع القيم الصغيرة، لكن القوة فضلت تحت الحد في كل التجارب."),
    ("03_Safety/01_safety_table.png", "Safety: 44 of 44 checks passed",
     "22 situations were simulated with both devices: E-STOP, lost electrodes, cut cables, drowsy user, broken sensors, weak battery and very stiff objects. The table gives the criterion and the "
     "measured value of each check. These are simulation results and not tests on a real device.",
     "الأمان: 44 من 44 اختبار", "22 موقف على الجهازين: طوارئ، قطب مفصول، كابل مقطوع، نعاس، حساس عطلان، بطارية ضعيفة، وجسم صلب جدا. النتائج محاكاة."),
    ("03_Safety/02_safety_scenarios.png", "Safety: E-STOP, electrode off and cut cable",
     "The user keeps contracting the muscle during the whole run. In the red areas a fault is present, and the hand opens every time although the muscle still asks for a grasp. The lowest plots "
     "show the mode of the supervisor. After a cut cable the hand opens after the watchdog time of 2.5 s.",
     "الأمان: طوارئ وقطب مفصول وكابل مقطوع", "المستخدم بيشد العضلة طول التجربة. في المناطق الحمرا فيه عطل، والإيد بتفتح كل مرة. بعد قطع الكابل بتفتح بعد 2.5 ثانية."),
    ("04_Data_and_Signals/01_example_windows_per_state.png", "Signals: one window of each state",
     "Top: 3 s of the recorded signal. Bottom: its spectrum with the delta, theta, alpha and beta bands. The large peak at 13 Hz is the mains interference of 50 Hz, folded by the "
     "sampling rate of 37 Hz. The features leave out this frequency range.",
     "الإشارات: نافذة من كل حالة", "فوق: 3 ثواني من الإشارة. تحت: الطيف. القمة عند 13 هرتز هي تشويش الكهربا 50 هرتز بعد التعيين بمعدل 37 هرتز، والخصائص بتستبعدها."),
    ("04_Data_and_Signals/02_spectrogram_182556.png", "Signals: recording 182556 over time",
     "Signal (top) and spectrogram (bottom) of the recording that drives both devices in the closed-loop runs. The strong line at 13 Hz is the mains interference. Its strength changes in blocks, "
     "which shows how the electrode contact changed during the session.",
     "الإشارات: تسجيل 182556", "الإشارة والطيف مع الزمن للتسجيل اللي بيشغل الجهازين. الخط القوي عند 13 هرتز هو تشويش الكهربا، وقوته بتتغير مع تلامس القطب."),
    ("04_Data_and_Signals/03_sensing_chain.png", "Signals: from the electrode to the program",
     "The AD620 amplifies the difference between two electrodes, the TL072 stages filter and amplify it, and the 16-bit ADS1115 converts it. This chain was built, and all EEG recordings of the "
     "project were made with it.",
     "الإشارات: من القطب للبرنامج", "الـ AD620 بيكبر الفرق بين قطبين، والـ TL072 بيفلتر ويكبر، والـ ADS1115 بيحول لأرقام 16 بت. الدايرة دي اتبنت فعلا وكل تسجيلات الـ EEG منها."),
    ("04_Data_and_Signals/04_frontend_bode.png", "Signals: frequency response of the analog circuit",
     "Calculated from the parts of the schematic. The gain is 87.4 dB in the middle of the EEG band. At 50 Hz it is only a few dB lower, so the circuit alone does not remove the mains interference "
     "and the software has to do it.",
     "الإشارات: الاستجابة الترددية للدايرة", "محسوبة من قيم المخطط. التكبير 87.4 dB في نص نطاق الـ EEG. عند 50 هرتز أقل بشوية بس، فالسوفتوير لازم يتعامل مع تشويش الكهربا."),
    ("04_Data_and_Signals/05_frontend_signals.png", "Signals: simulation of the analog circuit",
     "A test signal with alpha (10 Hz), beta (20 Hz), noise and mains interference passes the calculated circuit. The last plot shows what a program sees at 37 samples per second: 50 Hz appears at 13 Hz "
     "and 20 Hz appears at 17 Hz. The new board programs sample at 250 Hz, so this folding no longer happens.",
     "الإشارات: محاكاة الدايرة", "إشارة اختبار معدية في الدايرة المحسوبة. مع 37 عينة في الثانية الـ 50 هرتز بتظهر عند 13. برامج البوردات الجديدة بتقرا 250 عينة في الثانية فالمشكلة دي راحت."),
    ("04_Data_and_Signals/06_data_cleaning_examples.png", "Signals: quality check of the windows",
     "A window is not used when it is flat (electrode off), outside the range of the converter, or when it has a jump above 1 V (movement). 2306 windows are usable; 54 flat, 49 out of range and 6 movement "
     "windows were dropped. A slow drift is removed with a straight line.",
     "الإشارات: فحص جودة النوافذ", "النافذة بتترفض لو مسطحة أو برا المدى أو فيها قفزة أكبر من 1 فولت. 2306 نافذة سليمة، و54 مسطحة، و49 برا المدى، و6 حركة."),
    ("04_Data_and_Signals/07_data_audit.png", "Signals: check of the recordings",
     "Four checks of the 2 December 2026 recordings: the real sampling rate is 37 Hz, the first program rounded the voltage to 10 mV, the mains peak is at 13 Hz, and most windows are usable. These findings "
     "led to the new board programs: 250 samples per second and full resolution.",
     "الإشارات: مراجعة التسجيلات", "معدل العينات الحقيقي 37 هرتز، والبرنامج الأول كان بيقرب الجهد لـ 10 مللي فولت. علشان كده البرامج الجديدة 250 عينة في الثانية وبالدقة الكاملة."),
    ("04_Data_and_Signals/08_cleaning_study.png", "Signals: effect of the cleaning steps",
     "Seven ways of cleaning were compared (V0 to V6). The black bars are the way that is used: only the quality check, with the 13 Hz range left out of the features. A notch filter at 13 Hz removes the mains "
     "power, but it does not improve the classifier.",
     "الإشارات: دراسة التنظيف", "سبع طرق تنظيف اتقارنت. الأعمدة السودا هي الطريقة المستخدمة. فلتر 13 هرتز بيشيل التشويش لكن مش بيحسن المصنف."),
    ("04_Data_and_Signals/09_pseudo_label_by_recording.png", "Signals: states found in each recording",
     "Many recordings contain mostly one state. The clusters therefore follow the recording session as well as the mental state. This is the main limit of the data: labelled recordings with a fixed protocol are "
     "needed before the accuracy can be called an accuracy for mental states.",
     "الإشارات: الحالات في كل تسجيل", "تسجيلات كتير فيها حالة واحدة تقريبا، يعني التجميع بيتأثر بالجلسة. ده أهم حد في البيانات، ومحتاجين تسجيلات معلمة ببروتوكول ثابت."),
    ("05_EMG/01_emg_signal_chain_case1.png", "EMG, Case 1: from the muscle to the command (simulated)",
     "From top to bottom: muscle activation, electrode signal, envelope at the sensor output, and the normalised command. The green areas are the close command. The short twitch and the cable artefact between the "
     "contractions do not close the hand. No EMG was recorded in this project.",
     "EMG، الحالة 1: من العضلة للأمر (محاكاة)", "من فوق لتحت: نشاط العضلة، إشارة القطب، الـ envelope، والأمر. المناطق الخضرا أمر القفل. الرعشة القصيرة وحركة الكابل ما قفلوش الإيد."),
    ("05_EMG/01_emg_signal_chain_case2.png", "EMG, Case 2: from the muscle to the command (simulated)",
     "The same chain for the residual forearm muscle after an amputation. The electrode signal is weaker than in Case 1, so the calibration with rest and maximum contraction is needed to use the same thresholds.",
     "EMG، الحالة 2: من العضلة للأمر (محاكاة)", "نفس السلسلة لعضلة الساعد المتبقية. الإشارة أضعف من الحالة 1، فالمعايرة ضرورية علشان نفس الحدود تنفع."),
    ("05_EMG/02_emg_detection_case1.png", "EMG, Case 1: which contractions are detected (simulated)",
     "Contractions from 30 % of the maximum are always detected, and rest never closes the hand. The delay from the start of a contraction to the close command is 0.3 to 0.4 s; it is longer for very weak contractions.",
     "EMG، الحالة 1: كشف الانقباض (محاكاة)", "الانقباض من 30 % بيتكشف دايما، والراحة عمرها ما قفلت الإيد. التأخير من 0.3 لـ 0.4 ثانية."),
    ("05_EMG/02_emg_detection_case2.png", "EMG, Case 2: which contractions are detected (simulated)",
     "With the residual muscle, contractions from 25 % of the maximum are always detected. False closing at rest was not seen in the simulated trials.",
     "EMG، الحالة 2: كشف الانقباض (محاكاة)", "مع العضلة المتبقية الانقباض من 25 % بيتكشف دايما، ومفيش قفل غلط وقت الراحة."),
    ("06_Case1_Exoskeleton/01_mechanics.png", "Case 1, hand exoskeleton: mechanics",
     "Top: pull force of the actuator before and after the Bowden cable, with the measured range of HERO, and the force needed to close hands of different stiffness. Bottom: joint angles over the cable travel and the "
     "pose of a finger at 0, 30, 55 (cup) and 80 % of the travel.",
     "الحالة 1، الهيكل الخارجي: الميكانيكا", "فوق: قوة شد الماتور قبل وبعد الكابل، والقوة المطلوبة لإيد بصلابات مختلفة. تحت: زوايا المفاصل ووضع الصباع مع حركة الكابل."),
    ("06_Case1_Exoskeleton/02_closed_loop_eeg.png", "Case 1: driven by a real EEG recording",
     "Recording 182556 drives the simulated exoskeleton. In the green areas the state is Focused: the cables move, every finger stops at its force limit of 3 N, and the hand opens when the state changes. The hand reaches "
     "the cup after 4.23 s, and the highest actuator force is 78.4 N.",
     "الحالة 1: بتسجيل EEG حقيقي", "التسجيل 182556 بيشغل الهيكل في المحاكاة. وقت التركيز الكابلات بتتحرك وكل صباع بيقف عند 3 نيوتن. الإيد بتلمس الكوباية بعد 4.23 ثانية."),
    ("06_Case1_Exoskeleton/03_closed_loop_emg.png", "Case 1: driven by simulated EMG",
     "Three contractions of different strength close the hand three times. A weak contraction gives a lower force limit, so the user controls the strength of the grasp and not only open and close.",
     "الحالة 1: بـ EMG محاكاة", "تلات انقباضات بقوى مختلفة قفلوا الإيد تلات مرات. الانقباض الضعيف بيدي قوة أقل، يعني المستخدم بيتحكم في قوة القبضة."),
    ("06_Case1_Exoskeleton/04_eeg_emg_fusion.png", "Case 1: EEG and EMG together with a tired muscle",
     "The muscle starts the grasp and then gets tired (orange). With EMG alone the hand opens after 9.2 s. With EEG and EMG together the grasp is kept for 20.0 s, until the user relaxes.",
     "الحالة 1: EEG و EMG مع بعض", "العضلة بتبدأ القبضة وبعدين بتتعب. بالـ EMG لوحده الإيد بتفتح بعد 9.2 ثانية، ومع الاتنين بتفضل ماسكة 20 ثانية."),
    ("07_Case2_Prosthetic_Hand/01_mechanics.png", "Case 2, prosthetic hand: mechanics",
     "Top: positions of the index linkage and the three joint angles over the rod travel; one actuator bends three joints. Bottom: force-speed line of the linear actuator, and the highest contact force that each finger could give. "
     "The supervisor limits all fingers to 7 N (red line).",
     "الحالة 2، اليد الصناعية: الميكانيكا", "فوق: وضع وصلة السبابة وزوايا المفاصل، ماتور واحد بيتني تلات مفاصل. تحت: منحنى القوة والسرعة، وأقصى قوة لكل صباع. الحد 7 نيوتن."),
    ("07_Case2_Prosthetic_Hand/02_closed_loop_eeg.png", "Case 2: driven by a real EEG recording",
     "The same recording drives the simulated prosthetic hand. The hand touches the 40 mm object after 0.60 s and holds it with up to 6.85 N per finger. It opens in 0.36 s when the user relaxes.",
     "الحالة 2: بتسجيل EEG حقيقي", "نفس التسجيل بيشغل اليد الصناعية. بتلمس الجسم بعد 0.60 ثانية وتمسكه لحد 6.85 نيوتن لكل صباع، وبتفتح في 0.36 ثانية."),
    ("07_Case2_Prosthetic_Hand/03_closed_loop_emg.png", "Case 2: driven by simulated EMG",
     "Three contractions of the residual muscle give three grasps of 2.5, 5 and 7 N. The force follows the strength of the contraction, and the ripple of the envelope causes the small changes of the force.",
     "الحالة 2: بـ EMG محاكاة", "تلات انقباضات من العضلة المتبقية بيدوا تلات قبضات بقوى مختلفة، والقوة ماشية مع شدة الانقباض."),
    ("07_Case2_Prosthetic_Hand/04_eeg_emg_fusion.png", "Case 2: EEG and EMG together with a tired muscle",
     "With EMG alone the force falls when the muscle gets tired, and the hand opens after 12.4 s. With both signals the force stays constant for 22.5 s, until the state changes to Relaxed.",
     "الحالة 2: EEG و EMG مع بعض", "بالـ EMG لوحده القوة بتقل والإيد بتفتح بعد 12.4 ثانية. مع الاتنين القوة ثابتة 22.5 ثانية."),
    ("07_Case2_Prosthetic_Hand/05_multichannel_eeg.png", "Case 2: more EEG electrodes (synthetic data)",
     "Synthetic motor-imagery EEG, left against right hand. One channel gives 80 %, four channels 98 % and eight channels 100 %. The data are easy because they are synthetic; only the trend is useful: single grips need several electrodes.",
     "الحالة 2: أقطاب EEG أكتر (بيانات مصنوعة)", "بيانات مصنوعة لتخيل حركة الإيد. قناة واحدة 80 % وتمن قنوات 100 %. المهم الاتجاه: اختيار مسكات منفصلة محتاج أقطاب أكتر."),
]

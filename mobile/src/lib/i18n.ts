/**
 * App labels in Hindi, Marathi and English. The merchant's language comes from onboarding (profile.lang) and can be
 * switched from the Home header. Hindi/Marathi screens keep a small English line under headings so judges can follow.
 * Plain words over finance terms: "almost certain" instead of "85% chance", "₹11 हज़ार" instead of "₹11K".
 */
export type Lang = 'hi' | 'mr' | 'en';
export const LANGS: { k: Lang; label: string }[] = [{ k: 'hi', label: 'हिंदी' }, { k: 'mr', label: 'मराठी' }, { k: 'en', label: 'English' }];

type Entry = { en: string; hi: string; mr: string };
const S = {
  // tabs
  tab_home: { en: 'Home', hi: 'होम', mr: 'होम' },
  tab_munimji: { en: 'Munimji', hi: 'मुनीमजी', mr: 'मुनीमजी' },
  tab_hisaab: { en: 'Hisaab', hi: 'हिसाब', mr: 'हिशोब' },
  tab_udhaar: { en: 'Len-Den', hi: 'लेन-देन', mr: 'देणी-घेणी' },
  tab_bolo: { en: 'Bolo', hi: 'बोलो', mr: 'बोला' },
  // common
  listen: { en: 'Listen', hi: 'सुनिए', mr: 'ऐका' },
  stop: { en: 'Stop', hi: 'रोकें', mr: 'थांबवा' },
  munimji_says: { en: 'Munimji says', hi: 'मुनीमजी बता रहे हैं', mr: 'मुनीमजी सांगत आहेत' },
  today: { en: 'Today', hi: 'आज', mr: 'आज' },
  tomorrow: { en: 'Tomorrow', hi: 'कल', mr: 'उद्या' },
  in_days: { en: 'in {n} days', hi: '{n} दिन में', mr: '{n} दिवसांत' },
  days_n: { en: '{n} days', hi: '{n} दिन', mr: '{n} दिवस' },
  bank: { en: 'Bank', hi: 'बैंक', mr: 'बँक' },
  cash: { en: 'Cash', hi: 'नकद', mr: 'रोख' },
  paytm: { en: 'Paytm', hi: 'पेटीएम', mr: 'पेटीएम' },
  other_upi: { en: 'Other UPI', hi: 'दूसरे UPI', mr: 'इतर UPI' },
  card: { en: 'Card', hi: 'कार्ड', mr: 'कार्ड' },
  s_paytm: { en: 'Paytm QR', hi: 'पेटीएम QR', mr: 'पेटीएम QR' },
  s_other: { en: 'Other UPI & card', hi: 'दूसरे UPI और कार्ड', mr: 'इतर UPI आणि कार्ड' },
  s_cash: { en: 'Cash', hi: 'नकद', mr: 'रोख' },
  latest: { en: 'latest', hi: 'आख़िरी दिन', mr: 'शेवटचा दिवस' },
  computed: { en: 'Every number here is computed, not written by AI.', hi: 'यहाँ हर आँकड़ा हिसाब से निकला है, AI ने नहीं लिखा।', mr: 'इथला प्रत्येक आकडा हिशोबाने काढला आहे, AI ने लिहिलेला नाही.' },
  // home
  for_business: { en: 'for Business', hi: 'for Business', mr: 'for Business' },
  soundbox_online: { en: 'Soundbox on', hi: 'साउंडबॉक्स चालू', mr: 'साउंडबॉक्स सुरू' },
  yday_sales: { en: "YESTERDAY'S SALES", hi: 'कल की बिक्री', mr: 'कालची विक्री' },
  qr_only: { en: 'PAYTM QR ONLY', hi: 'सिर्फ़ पेटीएम QR', mr: 'फक्त पेटीएम QR' },
  vs_last: { en: 'vs last {d}', hi: 'पिछले {d} से', mr: 'मागील {d} पेक्षा' },
  meet_pill: { en: 'NEW · AI cash-flow manager', hi: 'नया · आपकी दुकान का AI मुनीम', mr: 'नवीन · तुमच्या दुकानाचा AI मुनीम' },
  meet_title: { en: 'Meet Munimji', hi: 'मिलिए मुनीमजी से', mr: 'मुनीमजींना भेटा' },
  meet_body: { en: 'Munimji warns you before money runs short, and fixes it with your permission: collect udhaar, adjust supplier payments, or find the right small loan.',
    hi: 'पैसे कम पड़ने से पहले मुनीमजी बताएगा, और आपकी इजाज़त से उपाय करेगा: उधार वसूली, सप्लायर का भुगतान आगे-पीछे, या सही छोटा लोन।',
    mr: 'पैसे कमी पडण्याआधी मुनीमजी सांगेल, आणि तुमच्या परवानगीने उपाय करेल: उधार वसुली, सप्लायरचे पेमेंट पुढे-मागे, किंवा योग्य छोटे कर्ज.' },
  activate: { en: 'Activate Munimji', hi: 'मुनीमजी चालू करें', mr: 'मुनीमजी सुरू करा' },
  gap_title: { en: '{day}: ~{g} short', hi: '{day} को ~{g} कम पड़ेंगे', mr: '{day}ला ~{g} कमी पडतील' },
  gap_sub: { en: '{date}: money may run short. Munimji has a plan ready, non-loan steps first.', hi: '{date}: पैसे कम पड़ सकते हैं। मुनीमजी के पास उपाय तैयार है, पहले बिना लोन वाले।', mr: '{date}: पैसे कमी पडू शकतात. मुनीमजीकडे उपाय तयार आहे, आधी कर्जाशिवायचे.' },
  in_n_days: { en: 'in {n} days', hi: '{n} दिन बाद', mr: '{n} दिवसांनी' },
  see_plan: { en: "See Munimji's plan", hi: 'मुनीमजी का उपाय देखें', mr: 'मुनीमजीचा उपाय पहा' },
  safe_title: { en: 'Next 14 days look safe', hi: 'अगले 14 दिन ठीक हैं', mr: 'पुढचे 14 दिवस ठीक आहेत' },
  safe_sub: { en: "No shortfall in the next 14 days. Scan your supplier bills so Munimji knows what's coming.", hi: 'अगले 14 दिन पैसों की कोई कमी नहीं दिख रही। सप्लायर के बिल स्कैन कीजिए ताकि मुनीमजी को आगे का पता रहे।', mr: 'पुढच्या 14 दिवसांत पैशांची कमी दिसत नाही. सप्लायरची बिले स्कॅन करा.' },
  money_now: { en: 'Money with you now', hi: 'अभी आपके पास', mr: 'आत्ता तुमच्याकडे' },
  sees_pct: { en: 'Munimji sees {p}% of your money', hi: 'मुनीमजी आपका {p}% पैसा देख रहा है', mr: 'मुनीमजी तुमचे {p}% पैसे पाहतो' },
  bank_apps: { en: 'Bank (PhonePe, GPay…)', hi: 'बैंक (PhonePe, GPay…)', mr: 'बँक (PhonePe, GPay…)' },
  cash_bolo: { en: 'Cash (by voice)', hi: 'नकद (बोलकर)', mr: 'रोख (बोलून)' },
  sb_private: { en: 'Soundbox is private now', hi: 'साउंडबॉक्स अभी चुप है', mr: 'साउंडबॉक्स आत्ता शांत आहे' },
  sb_speaking: { en: 'Soundbox may speak now', hi: 'साउंडबॉक्स अभी बोल सकता है', mr: 'साउंडबॉक्स आत्ता बोलू शकतो' },
  sb_app_only: { en: 'Munimji: app only', hi: 'मुनीमजी: सिर्फ़ ऐप में', mr: 'मुनीमजी: फक्त ॲपमध्ये' },
  sb_shop_closed: { en: 'Speaks money details only 7:30–9:30 am and 9–10:30 pm. Customers never hear your hisaab.', hi: 'पैसों की बात सिर्फ़ सुबह 7:30–9:30 और रात 9–10:30 बोलेगा। ग्राहक आपका हिसाब नहीं सुनेंगे।', mr: 'पैशांबद्दल फक्त सकाळी 7:30–9:30 आणि रात्री 9–10:30 बोलेल. ग्राहकांना तुमचा हिशोब ऐकू येणार नाही.' },
  sb_anytime: { en: 'Speaks money details anytime.', hi: 'पैसों की बात कभी भी बोल सकता है।', mr: 'पैशांबद्दल कधीही बोलू शकतो.' },
  sb_never: { en: 'Never speaks money aloud; everything comes to your phone.', hi: 'पैसों की बात कभी ज़ोर से नहीं; सब कुछ फ़ोन पर।', mr: 'पैशांबद्दल कधीही मोठ्याने नाही; सर्व फोनवर.' },
  sb_off: { en: 'The Soundbox stays silent. Everything is on your phone.', hi: 'साउंडबॉक्स चुप रहेगा। सब कुछ फ़ोन पर।', mr: 'साउंडबॉक्स शांत राहील. सर्व फोनवर.' },
  private_msgs: { en: 'Private messages from Munimji', hi: 'मुनीमजी के निजी संदेश', mr: 'मुनीमजीचे खाजगी संदेश' },
  a_khata: { en: 'Scan khata', hi: 'खाता स्कैन', mr: 'खाते स्कॅन' },
  a_bill: { en: 'Scan bill', hi: 'बिल स्कैन', mr: 'बिल स्कॅन' },
  a_bolo: { en: 'Bolo', hi: 'बोलो', mr: 'बोला' },
  a_brief: { en: 'Briefing', hi: 'सुबह की बात', mr: 'सकाळची माहिती' },
  salah_title: { en: 'Munimji ki salah', hi: 'मुनीमजी की सलाह', mr: 'मुनीमजीचा सल्ला' },
  see_all: { en: 'See all {n}', hi: 'सभी {n} देखें', mr: 'सर्व {n} पहा' },
  coming_up: { en: 'Coming up', hi: 'आने वाले भुगतान', mr: 'येणारी देणी' },
  all_payments: { en: 'All payments', hi: 'सब भुगतान', mr: 'सर्व देणी' },
  owe_you: { en: 'Customers owe you (udhaar)', hi: 'ग्राहकों पर उधार', mr: 'ग्राहकांकडे उधार' },
  view: { en: 'View', hi: 'देखें', mr: 'पहा' },
  just_received: { en: 'Just received', hi: 'अभी मिला', mr: 'आत्ता मिळाले' },
  // munimji tab
  m_sub: { en: "Next 14 days of your shop's money", hi: 'अगले 14 दिन का पैसा', mr: 'पुढच्या 14 दिवसांचे पैसे' },
  m_sees: { en: 'sees {p}%', hi: '{p}% दिखता है', mr: '{p}% दिसते' },
  bad_case: { en: 'bad case {x}', hi: 'बुरे हाल में {x}', mr: 'वाईट परिस्थितीत {x}' },
  no_short: { en: 'No shortfall in 14 days', hi: '14 दिन में कोई कमी नहीं', mr: '14 दिवसांत कमी नाही' },
  lowest: { en: 'Lowest likely balance: {x}', hi: 'सबसे कम: लगभग {x}', mr: 'सर्वात कमी: सुमारे {x}' },
  next14: { en: 'Next 14 days', hi: 'अगले 14 दिन', mr: 'पुढचे 14 दिवस' },
  tap_day: { en: 'Tap a day to see why', hi: 'दिन दबाकर वजह देखें', mr: 'दिवस दाबून कारण पहा' },
  includes: { en: 'Includes your bills, salary week, festivals and the Mumbai rain forecast.', hi: 'इसमें आपके बिल, तनख़्वाह का हफ़्ता, त्योहार और मुंबई की बारिश का अनुमान शामिल है।', mr: 'यात तुमची बिले, पगाराचा आठवडा, सण आणि मुंबईचा पावसाचा अंदाज आहे.' },
  why: { en: 'Why?', hi: 'क्यों?', mr: 'का?' },
  make_plan: { en: 'Make a plan', hi: 'उपाय बनाइए', mr: 'उपाय बनवा' },
  plan_title: { en: "Munimji's plan", hi: 'मुनीमजी का उपाय', mr: 'मुनीमजीचा उपाय' },
  no_loan: { en: 'NO LOAN', hi: 'बिना लोन', mr: 'कर्जाशिवाय' },
  loan: { en: 'LOAN', hi: 'लोन', mr: 'कर्ज' },
  haan_karo: { en: 'Haan, karo ({n})', hi: 'हाँ, करो ({n})', mr: 'हो, करा ({n})' },
  approval_note: { en: 'Nothing happens without your approval (rule R1).', hi: 'आपकी हाँ के बिना कुछ नहीं होगा।', mr: 'तुमच्या होकाराशिवाय काहीही होणार नाही.' },
  hear_munimji: { en: 'Hear it from Munimji', hi: 'मुनीमजी से सुनिए', mr: 'मुनीमजीकडून ऐका' },
  links_sent: { en: 'Payment links sent · {n}', hi: 'पेमेंट लिंक भेजे · {n}', mr: 'पेमेंट लिंक पाठवल्या · {n}' },
  links_note: { en: "Sent politely in your shop's name. Quiet hours 7 pm–8 am respected.", hi: 'आपकी दुकान के नाम से विनम्रता से भेजा। शाम 7 से सुबह 8 तक कोई संदेश नहीं।', mr: 'तुमच्या दुकानाच्या नावाने नम्रपणे पाठवले. संध्या 7 ते सकाळी 8 संदेश नाही.' },
  gap_still: { en: 'Links sent · gap still {x} until customers pay', hi: 'लिंक भेजे · ग्राहकों के पैसे आने तक कमी {x}', mr: 'लिंक पाठवल्या · ग्राहकांचे पैसे येईपर्यंत कमी {x}' },
  gap_closed: { en: 'Gap closed: Thursday is safe', hi: 'कमी पूरी: गुरुवार सुरक्षित', mr: 'कमी भरून निघाली: गुरुवार सुरक्षित' },
  counts_arrival: { en: 'Munimji counts money only when it actually arrives. Watch the gap shrink as each customer pays.', hi: 'मुनीमजी पैसा तभी गिनता है जब वह सच में आए। हर ग्राहक के पैसे देने पर कमी घटती दिखेगी।', mr: 'पैसे खरोखर आल्यावरच मुनीमजी मोजतो. प्रत्येक ग्राहकाने पैसे दिल्यावर कमी घटताना दिसेल.' },
  // forecast chart
  r_safe: { en: 'Safe', hi: 'ठीक', mr: 'ठीक' },
  r_tight: { en: 'Tight', hi: 'तंग', mr: 'तंग' },
  r_short: { en: 'May run short', hi: 'कम पड़ सकता है', mr: 'कमी पडू शकते' },
  big_pay: { en: 'Big payment', hi: 'बड़ा भुगतान', mr: 'मोठे देणे' },
  likely_line: { en: 'Likely money in hand', hi: 'लगभग पास में पैसा', mr: 'अंदाजे हातातील पैसे' },
  range: { en: 'Good day ↔ bad day', hi: 'अच्छा दिन ↔ बुरा दिन', mr: 'चांगला दिवस ↔ वाईट दिवस' },
  short_by: { en: 'Likely short by', hi: 'लगभग इतना कम', mr: 'सुमारे इतके कमी' },
  in_hand: { en: 'Likely in hand', hi: 'लगभग पास में', mr: 'अंदाजे हातात' },
  short_word: { en: 'short', hi: 'कम', mr: 'कमी' },
  exp_sales: { en: 'Expected sales', hi: 'बिक्री की उम्मीद', mr: 'अपेक्षित विक्री' },
  salary_week: { en: 'salary week', hi: 'तनख़्वाह का हफ़्ता', mr: 'पगाराचा आठवडा' },
  udhaar_back: { en: 'Udhaar expected back', hi: 'उधार वापस आने की उम्मीद', mr: 'उधार परत येण्याची अपेक्षा' },
  rain_line: { en: 'Rain forecast {mm} mm · fewer customers counted', hi: 'बारिश का अनुमान {mm} मिमी · कम ग्राहक गिने', mr: 'पावसाचा अंदाज {mm} मिमी · कमी ग्राहक धरले' },
  bad_good: { en: 'On a bad day {a} · on a good day {b}', hi: 'बुरे दिन {a} · अच्छे दिन {b}', mr: 'वाईट दिवशी {a} · चांगल्या दिवशी {b}' },
  x_short: { en: '{x} short', hi: '{x} कम', mr: '{x} कमी' },
  x_hand: { en: '{x} in hand', hi: '{x} पास में', mr: '{x} हातात' },
  // hisaab
  h_sub: { en: "your shop's numbers till {d}", hi: 'आपकी दुकान का हिसाब, {d} तक', mr: 'तुमच्या दुकानाचा हिशोब, {d} पर्यंत' },
  salah_pill: { en: 'Salah', hi: 'सलाह', mr: 'सल्ला' },
  p_days: { en: '{n} days', hi: '{n} दिन', mr: '{n} दिवस' },
  sales_last: { en: 'Sales · last {n} days', hi: 'बिक्री · पिछले {n} दिन', mr: 'विक्री · मागील {n} दिवस' },
  qr_only_s: { en: 'Paytm QR only', hi: 'सिर्फ़ पेटीएम QR', mr: 'फक्त पेटीएम QR' },
  vs_prev: { en: 'vs previous {n} days', hi: 'पिछले {n} दिन से', mr: 'मागील {n} दिवसांपेक्षा' },
  per_day: { en: 'Per day', hi: 'रोज़ाना', mr: 'रोज' },
  paytm_pay: { en: 'Paytm payments', hi: 'पेटीएम पेमेंट', mr: 'पेटीएम पेमेंट' },
  avg_bill: { en: 'Avg Paytm bill', hi: 'औसत बिल', mr: 'सरासरी बिल' },
  qr_note: { en: 'Paytm sees only its own QR. Activate Munimji and link your bank to see PhonePe, GPay and card sales too.', hi: 'पेटीएम सिर्फ़ अपना QR देखता है। मुनीमजी चालू करके बैंक जोड़िए, PhonePe, GPay और कार्ड की बिक्री भी दिखेगी।', mr: 'पेटीएम फक्त स्वतःचा QR पाहतो. मुनीमजी सुरू करून बँक जोडा, PhonePe, GPay आणि कार्ड विक्रीही दिसेल.' },
  money_from: { en: 'Where your money comes from', hi: 'पैसा कहाँ से आता है', mr: 'पैसे कुठून येतात' },
  last30: { en: 'Last 30 days', hi: 'पिछले 30 दिन', mr: 'मागील 30 दिवस' },
  link_bank: { en: 'Link bank to see', hi: 'देखने के लिए बैंक जोड़ें', mr: 'पाहण्यासाठी बँक जोडा' },
  tell_voice: { en: 'Tell Munimji by voice', hi: 'मुनीमजी को बोलकर बताइए', mr: 'मुनीमजीला बोलून सांगा' },
  best_day: { en: '{d} is your best day', hi: '{d} आपका सबसे अच्छा दिन है', mr: '{d} तुमचा सर्वात चांगला दिवस आहे' },
  best_sub: { en: 'Average sales per weekday, last 8 weeks. {p}% above your average day; slowest is {s}.', hi: 'पिछले 8 हफ़्ते, हर दिन की औसत बिक्री। आम दिन से {p}% ज़्यादा; सबसे धीमा {s}।', mr: 'मागील 8 आठवडे, प्रत्येक वाराची सरासरी विक्री. नेहमीपेक्षा {p}% जास्त; सर्वात कमी {s}.' },
  salary_lift: { en: 'Salary weeks (1st–7th) sell {p}% more than other weeks.', hi: 'तनख़्वाह वाले हफ़्ते (1–7 तारीख) में बिक्री {p}% ज़्यादा।', mr: 'पगाराच्या आठवड्यात (1–7 तारीख) विक्री {p}% जास्त.' },
  due14: { en: 'Payments due · 14 days', hi: '14 दिन में देना है', mr: '14 दिवसांत द्यायचे' },
  nothing_due: { en: "Nothing due. Scan supplier bills so Munimji knows what's coming.", hi: 'कुछ देना नहीं है। सप्लायर के बिल स्कैन कीजिए।', mr: 'काहीही देणे नाही. सप्लायरची बिले स्कॅन करा.' },
  can_split: { en: 'can be split', hi: 'बाँट सकते हैं', mr: 'विभागू शकता' },
  from_bill: { en: 'from scanned bill', hi: 'स्कैन बिल से', mr: 'स्कॅन बिलातून' },
  edi_line: { en: 'Plus {x} every day for your {l} repayment.', hi: 'साथ में रोज़ {x} {l} लोन की किस्त।', mr: 'शिवाय रोज {x} {l} कर्जाचा हप्ता.' },
  loading: { en: 'Loading your numbers…', hi: 'हिसाब ला रहे हैं…', mr: 'हिशोब आणत आहे…' },
  // udhaar
  u_title: { en: 'Len-Den', hi: 'लेन-देन', mr: 'देणी-घेणी' },
  u_sub: { en: 'money to collect and bills to pay', hi: 'जो पैसा आना है, और जो देना है', mr: 'येणारे पैसे आणि द्यायची बिले' },
  seg_lena: { en: 'To collect', hi: 'लेना है', mr: 'घ्यायचे' },
  seg_dena: { en: 'To pay', hi: 'देना है', mr: 'द्यायचे' },
  add_udhaar: { en: 'Write udhaar', hi: 'उधार लिखें', mr: 'उधार लिहा' },
  add_bill: { en: 'Add a bill', hi: 'बिल जोड़ें', mr: 'बिल जोडा' },
  f_name: { en: 'Customer name', hi: 'ग्राहक का नाम', mr: 'ग्राहकाचे नाव' },
  f_payee: { en: 'Supplier / who to pay', hi: 'सप्लायर / किसे देना है', mr: 'सप्लायर / कोणाला द्यायचे' },
  f_amount: { en: 'Amount ₹', hi: 'रकम ₹', mr: 'रक्कम ₹' },
  f_due: { en: 'Due', hi: 'कब देना है', mr: 'कधी द्यायचे' },
  due_today: { en: 'Today', hi: 'आज', mr: 'आज' },
  due_tmr: { en: 'Tomorrow', hi: 'कल', mr: 'उद्या' },
  due_3: { en: 'In 3 days', hi: '3 दिन में', mr: '3 दिवसांत' },
  due_7: { en: 'In 7 days', hi: '7 दिन में', mr: '7 दिवसांत' },
  save: { en: 'Save', hi: 'सेव करें', mr: 'सेव्ह करा' },
  bills_due: { en: 'Bills due · {n}', hi: 'देने वाले बिल · {n}', mr: 'द्यायची बिले · {n}' },
  next7: { en: 'Next 7 days', hi: 'अगले 7 दिन', mr: 'पुढील 7 दिवस' },
  flexible: { en: 'can be split', hi: 'बाँट सकते हैं', mr: 'वाटू शकतो' },
  fixed: { en: 'fixed date', hi: 'तय तारीख', mr: 'ठरलेली तारीख' },
  no_bills: { en: 'No bills yet. Scan a supplier bill or type it in.', hi: 'अभी कोई बिल नहीं। सप्लायर का बिल स्कैन करें या लिखें।', mr: 'अजून बिल नाही. सप्लायरचे बिल स्कॅन करा किंवा लिहा.' },
  added_ok: { en: 'Added. Forecast updated.', hi: 'जुड़ गया। हिसाब अपडेट हुआ।', mr: 'जोडले. हिशोब अपडेट झाला.' },
  to_collect_n: { en: 'Still to collect · {n} customers', hi: 'वसूलना है · {n} ग्राहक', mr: 'वसूल करायचे · {n} ग्राहक' },
  via_paytm: { en: 'Collected via Paytm', hi: 'पेटीएम से मिला', mr: 'पेटीएमने मिळाले' },
  oldest: { en: 'Oldest: {n}, {a} for {d} days.', hi: 'सबसे पुराना: {n}, {a}, {d} दिन से।', mr: 'सर्वात जुने: {n}, {a}, {d} दिवसांपासून.' },
  collect_btn: { en: 'Collect with Munimji', hi: 'मुनीमजी से वसूली', mr: 'मुनीमजीकडून वसुली' },
  collect_note: { en: 'Polite Paytm links in your shop\'s name, only after you say "Haan, karo".', hi: 'आपकी दुकान के नाम से पेटीएम लिंक, सिर्फ़ आपकी "हाँ" के बाद।', mr: 'तुमच्या दुकानाच्या नावाने पेटीएम लिंक, फक्त तुमच्या "हो" नंतर.' },
  no_khata: { en: 'No khata yet', hi: 'अभी खाता नहीं है', mr: 'अजून खाते नाही' },
  no_khata_sub: { en: 'Take a photo of your udhaar notebook. Munimji reads Hindi and Marathi handwriting, and you check every line.', hi: 'उधार की कॉपी की फ़ोटो लीजिए। मुनीमजी हिंदी और मराठी लिखावट पढ़ता है, और हर लाइन आप जाँचते हैं।', mr: 'उधारीच्या वहीचा फोटो घ्या. मुनीमजी हिंदी आणि मराठी हस्ताक्षर वाचतो, प्रत्येक ओळ तुम्ही तपासता.' },
  to_collect: { en: 'To collect', hi: 'वसूलना है', mr: 'वसूल करायचे' },
  paid_back: { en: 'Paid back', hi: 'वापस मिला', mr: 'परत मिळाले' },
  age_since: { en: '{n} days · since {d}', hi: '{n} दिन · {d} से', mr: '{n} दिवस · {d} पासून' },
  paid_on: { en: 'paid {d}', hi: '{d} को मिला', mr: '{d} ला मिळाले' },
  st_open: { en: 'Open', hi: 'बाकी', mr: 'बाकी' },
  st_link: { en: 'Link sent', hi: 'लिंक भेजा', mr: 'लिंक पाठवली' },
  st_paid: { en: 'Paid', hi: 'मिल गया', mr: 'मिळाले' },
  scan_more: { en: 'Scan another page', hi: 'और पन्ना स्कैन करें', mr: 'आणखी पान स्कॅन करा' },
  b_0_7: { en: '0–7 days', hi: '0–7 दिन', mr: '0–7 दिवस' },
  b_8_14: { en: '8–14 days', hi: '8–14 दिन', mr: '8–14 दिवस' },
  b_15: { en: '15+ days', hi: '15+ दिन', mr: '15+ दिवस' },
  // live day
  live_today: { en: 'Today so far', hi: 'आज अभी तक', mr: 'आज आतापर्यंत' },
  live: { en: 'LIVE', hi: 'लाइव', mr: 'लाइव्ह' },
  n_sales: { en: '{n} sales', hi: '{n} बिक्री', mr: '{n} विक्री' },
  expected_day: { en: 'Usual for a whole {d}: {x}', hi: 'पूरे {d} की आम बिक्री: {x}', mr: 'पूर्ण {d} ची नेहमीची विक्री: {x}' },
  only_paytm_live: { en: 'Paytm QR only. Activate Munimji to see PhonePe, GPay, card and cash too.', hi: 'सिर्फ़ पेटीएम QR। PhonePe, GPay, कार्ड और नकद देखने के लिए मुनीमजी चालू कीजिए।', mr: 'फक्त पेटीएम QR. PhonePe, GPay, कार्ड आणि रोख पाहण्यासाठी मुनीमजी सुरू करा.' },
  udhaar_in: { en: 'udhaar', hi: 'उधार', mr: 'उधार' },
  spent_today: { en: 'Paid out today {x}', hi: 'आज दिए {x}', mr: 'आज दिले {x}' },
  aaj: { en: 'Today', hi: 'आज', mr: 'आज' },
  send_links: { en: 'Send Paytm links now', hi: 'अभी पेटीएम लिंक भेजें', mr: 'आत्ता पेटीएम लिंक पाठवा' },
  send_confirm: { en: 'Send a polite Paytm payment link to {n} customers ({x})? Quiet hours and the 3-day rule are respected.', hi: '{n} ग्राहकों ({x}) को विनम्र पेटीएम लिंक भेजें? रात में और 3 दिन में दोबारा नहीं भेजेगा।', mr: '{n} ग्राहकांना ({x}) नम्र पेटीएम लिंक पाठवायची? रात्री आणि 3 दिवसांत पुन्हा पाठवणार नाही.' },
  links_sent_toast: { en: '{n} payment links sent', hi: '{n} पेमेंट लिंक भेजे', mr: '{n} पेमेंट लिंक पाठवल्या' },
  full_plan: { en: 'See the full cash plan', hi: 'पूरा उपाय देखें', mr: 'पूर्ण उपाय पहा' },
  cancel: { en: 'Not now', hi: 'अभी नहीं', mr: 'आत्ता नाही' },
  // locked (before activation)
  lock_title: { en: 'Munimji is off', hi: 'मुनीमजी अभी बंद है', mr: 'मुनीमजी अजून बंद आहे' },
  lock_munimji: { en: 'Switch on Munimji to see the next 14 days of your money and get a plan before it runs short.', hi: 'अगले 14 दिन का हाल और पैसे कम पड़ने से पहले उपाय पाने के लिए मुनीमजी चालू कीजिए।', mr: 'पुढच्या 14 दिवसांचा अंदाज आणि पैसे कमी पडण्याआधी उपायासाठी मुनीमजी सुरू करा.' },
  lock_udhaar: { en: 'Switch on Munimji to track udhaar and supplier bills, and collect udhaar with Paytm links.', hi: 'खाते की फ़ोटो से उधार जोड़ने और पेटीएम लिंक से वसूलने के लिए मुनीमजी चालू कीजिए।', mr: 'खात्याच्या फोटोतून उधार जोडण्यासाठी आणि पेटीएम लिंकने वसूल करण्यासाठी मुनीमजी सुरू करा.' },
  lock_bolo: { en: 'Switch on Munimji to ask about your money by voice, in your language.', hi: 'अपनी भाषा में बोलकर पैसों का हाल पूछने के लिए मुनीमजी चालू कीजिए।', mr: 'तुमच्या भाषेत बोलून पैशांचा हिशोब विचारण्यासाठी मुनीमजी सुरू करा.' },
  lock_scan: { en: 'Switch on Munimji to read bills and khata pages.', hi: 'बिल और खाते के पन्ने पढ़वाने के लिए मुनीमजी चालू कीजिए।', mr: 'बिले आणि खात्याची पाने वाचण्यासाठी मुनीमजी सुरू करा.' },
  lock_p1: { en: 'Sees all your money with your consent: Paytm, PhonePe, GPay, card, cash', hi: 'आपकी इजाज़त से पूरा पैसा देखता है: पेटीएम, PhonePe, GPay, कार्ड, नकद', mr: 'तुमच्या परवानगीने सर्व पैसे पाहतो: पेटीएम, PhonePe, GPay, कार्ड, रोख' },
  lock_p2: { en: 'Warns you days before money runs short', hi: 'पैसे कम पड़ने से कई दिन पहले बताता है', mr: 'पैसे कमी पडण्याआधी काही दिवस सांगतो' },
  lock_p3: { en: 'Acts only after you say "Haan, karo"; never talks money in front of customers', hi: 'आपकी "हाँ" के बाद ही कुछ करता है; ग्राहकों के सामने पैसों की बात नहीं', mr: 'तुमच्या "हो" नंतरच काही करतो; ग्राहकांसमोर पैशांबद्दल बोलत नाही' },
  paytm_today: { en: 'What Paytm shows today: your Paytm QR sales (Hisaab tab).', hi: 'पेटीएम आज क्या दिखाता है: सिर्फ़ आपके पेटीएम QR की बिक्री (हिसाब टैब)।', mr: 'पेटीएम आज काय दाखवतो: फक्त तुमच्या पेटीएम QR ची विक्री (हिशोब टॅब).' },
  qr_banner: { en: 'This is what Paytm sees today: only your Paytm QR. Activate Munimji for all your money and the next 14 days.', hi: 'यह वही है जो पेटीएम आज देखता है: सिर्फ़ आपका पेटीएम QR। पूरा पैसा और अगले 14 दिन देखने के लिए मुनीमजी चालू कीजिए।', mr: 'हे पेटीएम आज पाहतो तेच: फक्त तुमचा पेटीएम QR. सर्व पैसे आणि पुढचे 14 दिवस पाहण्यासाठी मुनीमजी सुरू करा.' },
  // salah
  s_sub: { en: '{n} tips for your shop today', hi: 'आज आपकी दुकान के लिए {n} सलाह', mr: 'आज तुमच्या दुकानासाठी {n} सल्ले' },
  s_none: { en: 'Activate Munimji to get advice for your shop.', hi: 'सलाह पाने के लिए मुनीमजी चालू कीजिए।', mr: 'सल्ल्यासाठी मुनीमजी सुरू करा.' },
  s_note: { en: 'Every number comes from your own sales, bills, khata and the forecast. Nothing here is written by AI, and nothing happens without your OK.', hi: 'हर आँकड़ा आपकी अपनी बिक्री, बिल, खाते और अनुमान से है। यहाँ AI ने कुछ नहीं लिखा, और आपकी हाँ के बिना कुछ नहीं होगा।', mr: 'प्रत्येक आकडा तुमची विक्री, बिले, खाते आणि अंदाजातून आहे. इथे AI ने काही लिहिलेले नाही, आणि तुमच्या होकाराशिवाय काही होणार नाही.' },
  cta_gap: { en: 'See the plan', hi: 'उपाय देखें', mr: 'उपाय पहा' },
  cta_udhaar: { en: 'Collect with Munimji', hi: 'मुनीमजी से वसूली', mr: 'मुनीमजीकडून वसुली' },
  cta_payable: { en: 'See payments', hi: 'भुगतान देखें', mr: 'देणी पहा' },
  cta_weekday: { en: 'See sales', hi: 'बिक्री देखें', mr: 'विक्री पहा' },
  cta_forecast: { en: 'See forecast', hi: 'आगे का हाल देखें', mr: 'पुढचा अंदाज पहा' },
  cta_qr: { en: 'See payment mix', hi: 'पेमेंट देखें', mr: 'पेमेंट पहा' },
  cta_cash: { en: 'Bolo Munimji', hi: 'मुनीमजी को बोलिए', mr: 'मुनीमजीला सांगा' },
} satisfies Record<string, Entry>;

export type Key = keyof typeof S;

export function tr(lang: Lang, key: Key, vars?: Record<string, string | number>): string {
  let s = S[key][lang] ?? S[key].en;
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.split(`{${k}}`).join(String(v));
  return s;
}

/** English text, used as the small second line under Hindi/Marathi headings. */
export const en = (key: Key, vars?: Record<string, string | number>) => tr('en', key, vars);

const CTA: Record<string, Key> = { gap: 'cta_gap', udhaar: 'cta_udhaar', payable: 'cta_payable', weekday: 'cta_weekday', festival: 'cta_forecast',
  salary: 'cta_forecast', rain: 'cta_forecast', qr: 'cta_qr', cash: 'cta_cash' };
export const ctaKey = (id: string): Key => CTA[id] ?? 'cta_forecast';

/** Chance in words; the number stays alongside in small type. */
export function chanceWords(p: number, lang: Lang): string {
  const w = p >= 0.8 ? { en: 'Almost certain', hi: 'लगभग पक्का', mr: 'जवळजवळ नक्की' }
    : p >= 0.5 ? { en: 'Likely', hi: 'ज़्यादा संभावना', mr: 'शक्यता जास्त' }
      : p >= 0.2 ? { en: 'Possible', hi: 'हो सकता है', mr: 'होऊ शकते' } : { en: 'Unlikely', hi: 'कम संभावना', mr: 'शक्यता कमी' };
  return w[lang];
}

/** ₹ in words for big labels: ₹11 हज़ार, ₹1.2 लाख (English: ₹11K, ₹1.2L). */
export function inrWords(n: number, lang: Lang): string {
  const a = Math.abs(n), sg = n < 0 ? '−' : '';
  const k = { en: ['K', 'L'], hi: [' हज़ार', ' लाख'], mr: [' हजार', ' लाख'] }[lang];
  const f = (x: number) => (x >= 10 ? Math.round(x).toString() : x.toFixed(1).replace(/\.0$/, ''));
  if (a >= 1e5) return `${sg}₹${f(a / 1e5)}${k[1]}`;
  if (a >= 1e3) return `${sg}₹${f(a / 1e3)}${k[0]}`;
  return `${sg}₹${Math.round(a)}`;
}

const WD = { en: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], hi: ['रवि', 'सोम', 'मंगल', 'बुध', 'गुरु', 'शुक्र', 'शनि'], mr: ['रवि', 'सोम', 'मंगळ', 'बुध', 'गुरु', 'शुक्र', 'शनि'] };
const WD_FULL = { en: ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
  hi: ['रविवार', 'सोमवार', 'मंगलवार', 'बुधवार', 'गुरुवार', 'शुक्रवार', 'शनिवार'], mr: ['रविवार', 'सोमवार', 'मंगळवार', 'बुधवार', 'गुरुवार', 'शुक्रवार', 'शनिवार'] };
const WD1 = { en: ['S', 'M', 'T', 'W', 'T', 'F', 'S'], hi: ['र', 'सो', 'मं', 'बु', 'गु', 'शु', 'श'], mr: ['र', 'सो', 'मं', 'बु', 'गु', 'शु', 'श'] };
const MO = { en: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
  hi: ['जन', 'फ़र', 'मार्च', 'अप्रैल', 'मई', 'जून', 'जुल', 'अग', 'सित', 'अक्टू', 'नव', 'दिस'],
  mr: ['जाने', 'फेब्रु', 'मार्च', 'एप्रि', 'मे', 'जून', 'जुलै', 'ऑग', 'सप्टें', 'ऑक्टो', 'नोव्हें', 'डिसें'] };

const dt = (iso: string) => new Date(iso.slice(0, 10) + 'T00:00:00');
/** 'Thu 3 Dec' / 'गुरु 3 दिस' / 'गुरु 3 डिसें' */
export const dayL = (iso: string, lang: Lang, weekday = true) => { const d = dt(iso); return `${weekday ? WD[lang][d.getDay()] + ' ' : ''}${d.getDate()} ${MO[lang][d.getMonth()]}`; };
export const weekdayFull = (iso: string, lang: Lang) => WD_FULL[lang][dt(iso).getDay()];
export const weekdayInitial = (iso: string, lang: Lang) => WD1[lang][dt(iso).getDay()];
/** 'Sunday' (from the backend, English) -> local full weekday; 'Sun' -> local short */
export function weekdayName(enName: string, lang: Lang, short = false): string {
  const i = WD_FULL.en.findIndex((w) => w.toLowerCase().startsWith(enName.slice(0, 3).toLowerCase()));
  return i < 0 ? enName : short ? WD[lang][i] : WD_FULL[lang][i];
}

/** Backend line items are English; say the common ones in the merchant's language. */
export function labelL(label: string, lang: Lang): string {
  if (lang === 'en') return label;
  const L = (hi: string, mr: string) => (lang === 'hi' ? hi : mr);
  const l = label.toLowerCase();
  if (l.startsWith('daily restock')) return L('रोज़ का माल और खर्च', 'रोजचा माल आणि खर्च');
  if (l.startsWith('shop rent')) return L('दुकान का किराया', 'दुकानाचे भाडे');
  if (l.startsWith('paytm loan repayment')) return L('पेटीएम लोन की किस्त', 'पेटीएम कर्जाचा हप्ता');
  if (l.startsWith('money you have today')) return L('आज आपके पास', 'आज तुमच्याकडे');
  if (l.startsWith('expected sales')) return L('अब तक की बिक्री की उम्मीद', 'आतापर्यंतची अपेक्षित विक्री');
  if (l.startsWith('slower sales')) return L('आम दिनों से कम बिक्री', 'नेहमीपेक्षा कमी विक्री');
  if (l.startsWith('helper salary')) return L('हेल्पर की तनख़्वाह', 'मदतनीसाचा पगार') + (label.includes(':') ? label.slice(label.indexOf(':')) : '');
  if (l.includes('electricity')) return L('बिजली का बिल', 'वीज बिल');
  return label;
}

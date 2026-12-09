/**
 * Asol user test (plan E9) as a Google Form. Paste this file into a new project at script.google.com, run
 * createAsolUserTestForm once, and open the link it logs (View > Logs). The form collects no names or emails.
 *
 * Section 2 needs no app: it asks what each verdict screen means, using the app's own words
 * (src/web/src/i18n.json). If the app's wording changes, change the quoted words here too.
 * Section 3 needs the app open (in person, or once it is hosted) and three notice images named A, B and C, all
 * stamped "DEMO COPY — FAKE" where fake (data/cache/demo/ from `make rehearse`).
 */
function createAsolUserTestForm() {
  var form = FormApp.create("আসল (Asol) — নোটিশ যাচাই অ্যাপের পরীক্ষা");
  form.setDescription(
    "আসল একটা অ্যাপ, যেটা বলে দেয় কোনো সরকারি নোটিশ আসল কিনা। এই ফর্মে ১০ মিনিটের মতো লাগবে।\n" +
    "আপনার নাম বা ইমেইল নেওয়া হবে না। উত্তরগুলো অ্যাপটা ভালো করতে কাজে লাগবে, আর নাম ছাড়া কোনো মন্তব্য " +
    "উপস্থাপনায় উদ্ধৃত হতে পারে।");
  form.setCollectEmail(false);
  form.setAllowResponseEdits(false);

  form.addCheckboxItem()
    .setTitle("উপরের কথাগুলো পড়েছি, আর অংশ নিতে রাজি আছি।")
    .setChoiceValues(["আমি রাজি"])
    .setRequired(true);

  // Section 1: who answered
  form.addPageBreakItem().setTitle("১. আপনার সম্পর্কে");
  form.addMultipleChoiceItem().setTitle("আপনি কে?")
    .setChoiceValues(["ছাত্র / ছাত্রী", "সরকারি অফিসের কর্মী", "সাংবাদিক বা ফ্যাক্ট-চেকার", "চাকরিজীবী (বেসরকারি)"])
    .showOtherOption(true).setRequired(true);
  form.addMultipleChoiceItem().setTitle("বয়স")
    .setChoiceValues(["১৮–২৪", "২৫–৩৪", "৩৫–৪৪", "৪৫ বা বেশি"]).setRequired(true);
  form.addCheckboxItem().setTitle("কোনো সরকারি নোটিশ আসল কিনা, এখন আপনি কীভাবে যাচাই করেন?")
    .setChoiceValues(["সরকারি ওয়েবসাইটে খুঁজি", "পত্রিকা বা টিভিতে দেখি", "পরিচিত কাউকে জিজ্ঞেস করি",
                      "ফ্যাক্ট-চেক পেজ দেখি", "সাধারণত যাচাই করি না"])
    .showOtherOption(true).setRequired(true);
  form.addMultipleChoiceItem().setTitle("কখনো কোনো ভুয়া নোটিশ বিশ্বাস করেছেন বা শেয়ার করেছেন?")
    .setChoiceValues(["হ্যাঁ", "না", "নিশ্চিত না"]).setRequired(true);

  // Section 2: what each verdict means (no app needed). The first choice listed in each MEANINGS entry is the
  // right one; the choices are then put in a fixed mixed order so it is not always first.
  form.addPageBreakItem().setTitle("২. অ্যাপের ফলাফলের মানে")
    .setHelpText("অ্যাপ ছাড়াই উত্তর দিন। প্রতিটা প্রশ্নে অ্যাপের একটা ফলাফল দেখানো আছে। আপনার কাছে এর মানে কী?");
  var DONT_KNOW = "বুঝতে পারছি না";
  var MEANINGS = [
    ["✅ সরকারি নোটিশের সাথে মিলেছে",
     "এই লেখা সরকারি ওয়েবসাইটে প্রকাশিত একটা নোটিশের সাথে হুবহু মিলেছে",
     "নোটিশটা দেখতে সরকারি নোটিশের মতো", "সরকার এই নোটিশটা অনুমোদন করেছে"],
    ["🔴 পরিবর্তিত",
     "একটা আসল নোটিশের কিছু অংশ (যেমন তারিখ বা সংখ্যা) বদলানো হয়েছে",
     "নোটিশটা পুরোপুরি বানানো", "সরকার পরে নোটিশটা সংশোধন করেছে"],
    ["🔴 সরকারি রেকর্ডে নেই",
     "যে অফিসের নামে নোটিশ, তাদের প্রকাশিত নোটিশের মধ্যে এটা নেই",
     "অ্যাপের ইন্টারনেট সংযোগ নেই", "নোটিশটা মুছে ফেলা হয়েছে"],
    ["🟡 আসল, তবে এখন কার্যকর নয়",
     "নোটিশটা আসল, কিন্তু পরে আরেকটা নোটিশ এটা বদলে দিয়েছে বা বাতিল করেছে",
     "নোটিশটা ভুয়া", "নোটিশটা এখনো চালু হয়নি"],
    ["🔎 দাপ্তরিক নোটিশ পাওয়া গেছে — নিজে মিলিয়ে দেখুন",
     "অ্যাপ আসল নোটিশটা খুঁজে পেয়েছে আর পার্থক্যগুলো দেখাচ্ছে; মিলিয়ে দেখার কাজ আমার",
     "নোটিশটা আসল, আর কিছু করার দরকার নেই", "নোটিশটা ভুয়া"],
    ["⚪ যাচাই করা যাচ্ছে না",
     "অ্যাপ নিশ্চিত করে কিছু বলতে পারছে না; এর মানে আসলও না, ভুয়াও না",
     "নোটিশটা ভুয়া", "অ্যাপটা নষ্ট হয়ে গেছে"],
    ["✅ যাচাইকৃত (নোটিশের QR কোড স্ক্যান করার পর)",
     "QR কোডের ভেতরের গাণিতিক প্রমাণ মিলেছে: এই নোটিশটা সরকারি রেকর্ডে আছে",
     "QR কোডটা পড়া গেছে, এর বেশি কিছু না", "নোটিশটা যে কেউ বানাতে পারে"]
  ];
  for (var i = 0; i < MEANINGS.length; i++) {
    var m = MEANINGS[i], right = m[1], wrong = [m[2], m[3]];
    var choices = [wrong[0], wrong[1]];
    choices.splice(i % 3, 0, right);  // the right answer moves between the first three places
    choices.push(DONT_KNOW);
    form.addMultipleChoiceItem().setTitle("অ্যাপ দেখাচ্ছে: “" + m[0] + "” — এর মানে কী?")
      .setChoiceValues(choices).setRequired(true);
  }
  form.addMultipleChoiceItem()
    .setTitle("অ্যাপ বলল “🔴 পরিবর্তিত”, আর লাল দাগ দিয়ে একটা তারিখ দেখাল। এরপর আপনি কী করবেন?")
    .setChoiceValues(["নোটিশটা শেয়ার করব না, আর আসল নোটিশের লিংক দেখব", "তবুও শেয়ার করব",
                      "অ্যাপের কথা পাত্তা দেব না", DONT_KNOW])
    .setRequired(true);

  // Section 3: tasks with the app (plan E9: time to verdict)
  form.addPageBreakItem().setTitle("৩. অ্যাপ দিয়ে যাচাই")
    .setHelpText("অ্যাপ খোলা থাকলে এই অংশ করুন; না থাকলে নিচে গিয়ে জমা দিন। আপনাকে A, B, C নামে তিনটা " +
                 "নোটিশের ছবি দেওয়া হবে। প্রতিটা অ্যাপে দিন, আর ফোনের স্টপওয়াচে সময় ধরুন: ছবি দেওয়া থেকে " +
                 "ফলাফল বোঝা পর্যন্ত।");
  var VERDICTS = ["✅ যাচাইকৃত", "✅ সরকারি নোটিশের সাথে মিলেছে", "🟡 আসল, তবে এখন কার্যকর নয়", "🔴 পরিবর্তিত",
                  "🔴 সরকারি রেকর্ডে নেই", "🔎 দাপ্তরিক নোটিশ পাওয়া গেছে — নিজে মিলিয়ে দেখুন",
                  "⚪ যাচাই করা যাচ্ছে না", "কোনো ফলাফল পাইনি"];
  var seconds = FormApp.createTextValidation().setHelpText("শুধু সংখ্যা, সেকেন্ডে (যেমন ২৫ হলে 25)")
    .requireNumberBetween(1, 3600).build();
  ["A", "B", "C"].forEach(function (n) {
    form.addSectionHeaderItem().setTitle("নোটিশ " + n);
    form.addMultipleChoiceItem().setTitle("নোটিশ " + n + ": অ্যাপ কোন ফলাফল দেখাল?").setChoiceValues(VERDICTS);
    form.addTextItem().setTitle("নোটিশ " + n + ": কত সেকেন্ড লাগল?").setValidation(seconds);
    form.addScaleItem().setTitle("নোটিশ " + n + ": ফলাফলটা কতটা বুঝেছেন?").setBounds(1, 5)
      .setLabels("একদম বুঝিনি", "পুরোপুরি বুঝেছি");
  });

  // Section 4: opinion
  form.addPageBreakItem().setTitle("৪. আপনার মতামত");
  form.addScaleItem().setTitle("এই অ্যাপের ফলাফলে আপনি কতটা ভরসা করবেন?").setBounds(1, 5)
    .setLabels("একদম না", "পুরোপুরি").setRequired(true);
  form.addScaleItem().setTitle("কোনো নোটিশ শেয়ার করার আগে এই অ্যাপ ব্যবহার করবেন?").setBounds(1, 5)
    .setLabels("কখনো না", "সবসময়").setRequired(true);
  form.addParagraphTextItem().setTitle("কোন অংশটা সবচেয়ে বিভ্রান্তিকর বা কঠিন লেগেছে?");
  form.addParagraphTextItem().setTitle("আর কিছু বলতে চান? (নাম ছাড়া উদ্ধৃত হতে পারে)");

  Logger.log("Share this link: " + form.getPublishedUrl());
  Logger.log("Edit the form here: " + form.getEditUrl());
}

// Texts about the species and the project. Every measured number comes from data/model.json instead.

// status: IUCN Red List, worldwide (not Pakistan's own list). sound: the audio classifier was trained on its call.
export const SPECIES = {
  leopard: { latin: 'Panthera pardus', status: 'Vulnerable', look: 'Yellow coat with dark rosettes, long tail, powerful low body.',
    where: 'Mostly the northern hill forests. In the south it is very rare, with records from the Kirthar range and Balochistan.',
    confused: 'Cheetah and other spotted cats. Before our own training, the ready-made model often called leopards "cheetah".',
    note: 'The most reliable species in the project. A leopard lying still in a tree is often missed in single frames.' },
  chinkara: { latin: 'Gazella bennettii', status: 'Least Concern', look: 'Small, slim, sandy gazelle with a white belly and ringed, nearly straight horns.',
    where: 'Deserts and dry hills: Thar, Cholistan, Kirthar and Balochistan.',
    confused: 'Impala, blackbuck and other small antelopes.',
    note: 'When the model says chinkara it is almost always right, but it misses many that are small or far away.' },
  wild_boar: { latin: 'Sus scrofa', status: 'Least Concern', look: 'Heavy dark body, long snout, bristly back. Young ones are striped.',
    where: 'Forests along the Indus, reed beds and farmland in Sindh and Punjab.',
    confused: 'Dark dogs, dark backpacks and distant people in dark clothes. All of these happened in our test clips, the people still do.',
    note: 'Much better since the latest training, which added more than 400 photos, some of them real night shots. Pig-like animals such as peccaries are still called wild boar.' },
  striped_hyena: { latin: 'Hyaena hyaena', status: 'Near Threatened', look: 'Grey to sandy, black stripes, a mane along the back, back sloping down to the tail.',
    where: 'Dry hills and semi-desert of Sindh and Balochistan. Active at night.',
    confused: 'Spotted hyena (an African animal). Spotted hyena photos were added as counter-examples.',
    note: 'Its stripes make it one of the easier species by day. Real night recordings have not been tested yet.' },
  golden_jackal: { latin: 'Canis aureus', status: 'Least Concern', look: 'Dog-like, sandy to grey-brown, bushy tail with a dark tip.',
    where: 'Nearly everywhere: riverbanks, farmland, edges of towns.',
    confused: 'Coyotes, wolves, dogs and foxes.',
    note: 'Found more often since the latest training, but still missed in packs, in long grass or at dusk. Its howl helps the sound side.' },
  indian_peafowl: { latin: 'Pavo cristatus', status: 'Least Concern', look: 'Male: blue neck and long green train. Female: brown and white, much less obvious.',
    where: 'Tharparkar and other parts of south-eastern Sindh, often close to villages.',
    confused: 'Other large birds. Females are harder than males.',
    note: 'Very good on a walking bird. Small, distant or fast-moving birds are missed.' },
  nilgai: { latin: 'Boselaphus tragocamelus', status: 'Least Concern', look: 'Horse-sized antelope. Bulls are blue-grey, cows and calves are brown.',
    where: 'Along the eastern border in Punjab and Sindh, in scrub and farmland.',
    confused: 'Elk, deer, horses and large antelopes.',
    note: 'Version 3 was trained mainly for this species: many more nilgai, and look-alikes as counter-examples.' },
  mugger: { latin: 'Crocodylus palustris', status: 'Vulnerable', look: 'Broad snout, grey-brown armoured body, lies flat on the bank or half under water.',
    where: 'Lakes, canals and wetlands of the lower Indus, for example Haleji and the Nara canal.',
    confused: 'Logs, rocks and other crocodile species.',
    note: 'Good on the bank, weak when only the head is above water. The latest version misses more of them than the one before.' },
}
export const SOUND_SPECIES = ['indian_peafowl', 'golden_jackal', 'wild_boar']

export const STEPS = [
  { id: 'input', title: 'Video or phone camera', tool: 'OpenCV, PyAV', short: 'Pictures and sound go in',
    what: 'An uploaded video is split into single pictures (frames) and a sound track. A phone sends its pictures over the local WiFi.',
    why: 'Pictures and sound are analysed separately, because each one catches things the other cannot.',
    detail: ['Videos: MP4, WebM, MOV, AVI, MKV up to 500 MB', 'Every 3rd frame is analysed, the frames between reuse the result', 'The phone camera sends pictures only, no sound'] },
  { id: 'detect', title: 'Finding animals', tool: 'YOLO11, YOLO-World, MegaDetector', short: 'What is in this picture?',
    what: 'Three models look at every analysed frame. The first knows our 8 species, the second only looks for people, the third finds any other animal. When the first names an animal, a fourth model checks that it is not a person.',
    why: 'Without the third one, an elk would be forced into one of the 8 names. Now most such animals are reported as "unknown animal". And without the check, hikers in dark clothes were called wild boar.',
    detail: ['Species model: YOLO11n, trained by us, at least 40% confidence', 'Person model: YOLO11n (COCO), at least 40%', 'Any animal: YOLO-World, at least 35%, only where the others found nothing', 'Second look: an unknown animal is cut out, enlarged and shown to the species model again, which must then be 80% sure', 'Person check: MegaDetector, only on frames where a species was named'] },
  { id: 'track', title: 'Tracking', tool: 'ByteTrack', short: 'Is it the same animal as before?',
    what: 'Boxes in following frames are joined into one track with a number, such as #3. All frames of a track vote on its name.',
    why: 'One bad frame cannot change the name. On our test clips, name changes on the same animal fell from 163 to 6.',
    detail: ['A track counts only after 5 detections', 'A track survives 3 seconds without being seen', '"Unknown animal" votes count half', 'Moving or in place is measured too, after taking off the motion of the camera'] },
  { id: 'sound', title: 'Sound analysis', tool: 'YAMNet', short: 'What can be heard?',
    what: 'The sound track is cut into pieces of about one second. YAMNet knows 521 kinds of sound, which we group into danger, human, animal and background.',
    why: 'A chainsaw or an engine can be heard long before anyone is in the picture.',
    detail: ['A danger sound must last two pieces in a row, about 1.4 s', 'Extra rules stop wind being taken for a vehicle and thunder for an explosion', 'Our own classifier hears peafowl, jackal and boar calls, used only as a hint'] },
  { id: 'fusion', title: 'Fusion', tool: 'Own rules', short: 'Do picture and sound agree?',
    what: 'Tracks and sounds at most 5 seconds apart are put together. A matching call raises the confidence of a species.',
    why: 'A person is one thing. A person and a chainsaw at the same moment mean something else.',
    detail: ['Sound never overrules what the camera saw', 'Sound alone never names an animal', 'The same step decides the alert level, for when alerts are switched on'] },
  { id: 'result', title: 'Results', tool: 'FastAPI, SQLite, React', short: 'Everything you see here',
    what: 'The video with boxes, every track, every sound and a full log are stored on this PC and shown in this dashboard.',
    why: 'Each result can be checked: every name leads back to the moment in the video.',
    detail: ['Updates arrive live through a WebSocket', 'The log can be downloaded as CSV', 'Nothing leaves this PC'] },
]

export const WORDS = [
  ['Detection', 'One box in one frame. A 10-second video can have hundreds.'],
  ['Track', 'All detections of the same animal or person, joined over time. If an animal leaves and comes back later, it gets a new track, so the number of tracks is the highest possible number of individuals.'],
  ['Confidence', 'How sure the model is about one box, from 0 to 100%. It is not the chance of being right.'],
  ['Vote', 'Every detection of a track votes for a name with its confidence. The name with the most votes wins.'],
  ['Sure, unsure', 'A reading aid for a track. Sure: at least 80% of the votes and a best confidence of 70% or more. Unsure: under 60% of the votes, best confidence under 45%, or fewer than 8 detections. Fairly sure: everything between. A sure model can still be wrong.'],
  ['Precision', 'When the model gives a name, how often is it right?'],
  ['Recall', 'Of all animals really in the photos, how many does it find?'],
  ['mAP@50', 'One overall score from 0 to 1 that joins precision and recall over all species. A box counts when it covers the animal at least half.'],
  ['False alarm', 'A photo without any of the 8 species, in which the model still claims one.'],
]

// state: done | part | off (built, switched off in this version) | later
export const OBJECTIVES = [
  ['Detect and name animals and people in real time', 'done', '8 species, people and "unknown animal", in uploaded videos and live from a phone.'],
  ['Notice unusual or harmful activity', 'off', 'The rules work: a person together with a chainsaw or an engine is rated as a poaching risk. Alerts are hidden in this version.'],
  ['Web dashboard with detections and history', 'done', 'This dashboard: live view, videos, activity log and charts.'],
  ['Recognise species by sound', 'part', 'Danger and human sounds work. Calls are recognised for 3 species and used as a hint only. For the other 5 there are too few open recordings.'],
  ['Follow single animals and map their movement', 'part', 'Tracking works. The movement map is built and hidden until real camera locations exist. Seasonal movement needs months of recordings.'],
  ['Put endangered species first', 'off', 'Leopard, striped hyena, chinkara and mugger get a higher alert level. Hidden together with the alerts.'],
  ['Work by day and by night', 'part', 'The model was trained mostly with artificial night pictures. It has not been measured on real infrared recordings, and the night test clips are weak.'],
  ['Run in the cloud at no cost', 'later', 'Runs on one PC. Moving it online is planned as the last step.'],
]
export const LATER = ['Finer behaviour labels (grazing, resting, alert): only moving and in place are told apart, there is no labelled data for more', 'Email notifications', 'Cloud database instead of the local one', 'Checking the training boxes by hand']

export const STACK = [
  ['Detection', 'YOLOv11, OpenCV', 'YOLO11n, YOLO-World and MegaDetector, OpenCV', 'as'],
  ['Tracking', 'ByteTrack', 'ByteTrack with voting per track', 'as'],
  ['Sound', 'YAMNet, Librosa', 'YAMNet, own classifier, PyAV for reading sound', 'changed'],
  ['Training', 'Google Colab', 'Own PC with a GTX 1660', 'changed'],
  ['Backend', 'FastAPI, WebSockets', 'FastAPI, WebSockets', 'as'],
  ['Dashboard', 'React, TailwindCSS, Chart.js', 'React, TailwindCSS, Chart.js', 'as'],
  ['Database', 'Firebase Firestore', 'SQLite on this PC for now', 'open'],
  ['Notifications', 'EmailJS', 'Not connected yet', 'open'],
  ['Hosting', 'Vercel, Render', 'This PC for now', 'open'],
]

export const LIMITS = [
  ['Test boxes were not checked by hand', 'The boxes in the test photos were drawn by two other models. The scores can be a little too good or too bad.'],
  ['Photos are easier than the field', 'Most photos are clear daytime shots from iNaturalist. Real camera traps are darker, further away and often blurred.'],
  ['Night is weak', 'Most night pictures in the training are artificial. On our two wild boar night and dusk clips the boar is found in only one.'],
  ['Only 8 species', 'Every other animal should come out as "unknown animal", but sometimes gets one of the 8 names. An elk in our test clip is still called nilgai, and in the hiking clip a black dog is called wild boar.'],
  ['Tracks are not individuals', 'An animal that leaves and returns is counted twice.'],
]

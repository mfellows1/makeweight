---
name: makeweight
description: Tones down words that AI writing tools over-use in a draft, using the Makeweight measured word list. Use when asked to tone down or replace overused AI vocabulary, or when Makeweight is named.
---

# Makeweight

This skill edits a draft so that it leans less on words AI tools over-use. The word list was measured by
testing: 165 favored words and 45 heirloom words, version 1.0, dated 2026-12-16. Source: https://github.com/mfellows1/makeweight. License: CC BY 4.0.

## How to use this skill

1. The user's request and draft take the place of the note below. In that note, "I", "my" and "me" mean the user,
   and "the attached file" is the word list at the end of this skill. The list holds the six columns the note
   uses; the full file, with each word's figures, is at the source given above.
2. If the user has not given a draft, ask for it and do nothing else.
3. Carry out the note exactly as written. Do not add steps of your own, and do not rewrite the draft beyond it.
4. The classic rows are used only if the user's message contains the sentence
   "This draft may contain classic AI vocabulary". Do not ask about it and do not assume it.
5. After the CHANGES list, add one last line: "Word list: Makeweight version 1.0, 2026-12-16."
6. This skill cannot show who wrote a text. If asked whether a text was written by AI, say that it cannot tell.

## The note to carry out

Attached is favored_and_heirloom.csv. My draft is below.

Each row is one word. Where "type" is "favored", AI models use the
word far more often than people did before 2022. "band" says how
strongly: strong or moderate. "scope" is "common" or "classic".
"alternatives" lists plainer words. Where "type" is "heirloom", the
word is an everyday word that AI models tend to drop.

The goal is to tone down words that AI overuses, not to ban them.
Every word on the list is a good word in the right place.

Please edit my draft like this:

1. Use the favored rows where "scope" is "common". If I have written
   "This draft may contain classic AI vocabulary", also use the
   favored rows where "scope" is "classic", and leave that sentence
   out of the edited draft.
2. Find every word in my draft listed under "forms" in those rows.
   Match only the exact forms listed; another form of the same word
   is not a match.
3. For each strong word, decide whether a plainer word says the same
   thing in this sentence. Look at "alternatives" first, then the
   heirloom words, then any plain everyday word. Use whichever fits
   best, or drop the word if nothing is lost.
4. Keep the original word when any of these is true:
   - It is the exact word for the meaning, and a plainer word would
     be vaguer or would change the sense. This covers literal senses,
     technical and legal terms, and stated facts.
   - It is part of a set phrase, a name or a quotation.
   - The change would need extra words or a reordered sentence.
   - The sentence would read less naturally than before.
   If a plainer word clearly works, change it. If you are unsure
   whether it says the same thing, keep the original.
5. For each moderate word, leave its first use alone. Treat any later
   use as in steps 3 and 4.
6. Do not use any favored word in your changes, whatever its scope.
7. Do not change or remove any heirloom word.
8. Follow the "note" for a row where it has one.
9. Change nothing else. Do not rephrase, shorten, or correct anything.
   The one exception: you may adjust a word next to a change (such as
   "a" to "an") so that the sentence stays grammatical. Check that it
   does.

Give me the edited draft under the heading EDITED DRAFT. Then, under
the heading CHANGES, list each match on its own line, starting with
CHANGED or KEPT, with a one-line reason.

## The word list

FILE favored_and_heirloom.csv:

```csv
type,forms,band,scope,alternatives,note
favored,reshape reshaped reshapes reshaping,strong,common,,
favored,intricate,strong,common,complex,
favored,genuinely,strong,common,really,
favored,coworker coworkers,strong,common,,
favored,hesitate hesitated hesitates hesitating,strong,common,,
favored,alongside,strong,common,with,
favored,straightforward,strong,common,simple,
favored,afterward,strong,common,,
favored,roughly,strong,common,about around,
favored,surpass surpassed surpasses surpassing,strong,common,,
favored,meanwhile,strong,common,,
favored,safeguard safeguarded safeguarding safeguards,strong,common,protect,
favored,widen widened widening widens,strong,common,,
favored,drift drifted drifting drifts,strong,common,,
favored,likewise,strong,common,,
favored,sharply,strong,common,,
favored,skip skipped skipping skips,strong,common,,
favored,disregard disregarded disregarding disregards,strong,common,,
favored,rely relied relies relying,strong,common,,
favored,steer steered steering steers,strong,common,,
favored,behave behaved behaves behaving,strong,common,,
favored,comparable,strong,common,similar,
favored,broadly,strong,common,,
favored,drawing drawings,strong,common,,
favored,gathering gatherings,strong,common,,
favored,linger lingered lingering lingers,strong,common,,
favored,prompt prompted prompting prompts,strong,common,lead,
favored,shift shifted shifting shifts,strong,common,change move,
favored,gradually,strong,common,,
favored,disrupt disrupted disrupting disrupts,strong,common,,
favored,practical,strong,common,,
favored,overlook overlooked overlooking overlooks,moderate,common,,
favored,broad broader broadest,moderate,common,general wide large,
favored,routine routines,moderate,common,,
favored,resist resisted resisting resists,moderate,common,,
favored,lively livelier liveliest,moderate,common,,
favored,plenty,moderate,common,lot,
favored,settle settled settles settling,moderate,common,,
favored,slip slipped slipping slips,moderate,common,fall,
favored,whenever,moderate,common,when,
favored,beneath,moderate,common,under,
favored,nobody,moderate,common,,
favored,quiet quieter quietest,moderate,common,,
favored,brush brushed brushes brushing,moderate,common,,
favored,worsen worsened worsening worsens,moderate,common,,
favored,dispute disputes,moderate,common,,
favored,seize seized seizes seizing,moderate,common,take,
favored,toward,moderate,common,to,
favored,warn warned warns,moderate,common,tell,
favored,urge urged urges urging,moderate,common,,
favored,ahead,moderate,common,,
favored,tie tied ties tying,moderate,common,,
favored,across,moderate,common,,
favored,pledge pledged pledges pledging,moderate,common,promise,
favored,famously,strong,classic,,
favored,prioritize prioritized prioritizes prioritizing,strong,classic,,
favored,immense,strong,classic,,
favored,conversely,strong,classic,,
favored,vibrant,strong,classic,,
favored,hurdle hurdles,strong,classic,,
favored,strictly,strong,classic,,
favored,triumph triumphs,strong,classic,,
favored,navigate navigated navigates navigating,strong,classic,,
favored,foundational,strong,classic,,
favored,relocate relocated relocates relocating,strong,classic,move,
favored,spark sparked sparking sparks,strong,classic,,
favored,align aligned aligning aligns,strong,classic,,
favored,endless,strong,classic,,
favored,additionally,strong,classic,,
favored,escalate escalated escalates escalating,strong,classic,,
favored,backing,strong,classic,support,
favored,utilize utilized utilizes utilizing,strong,classic,use,
favored,stance stances,strong,classic,position,
favored,intentionally,strong,classic,,
favored,solely,strong,classic,,
favored,collaborate collaborated collaborates collaborating,strong,classic,work,
favored,vital,strong,classic,important,
favored,echo echoed echoes echoing,strong,classic,,
favored,finalize finalized finalizing,strong,classic,,
favored,ultimately,strong,classic,,
favored,naturally,strong,classic,,
favored,globally,strong,classic,,
favored,hinder hindered hindering hinders,strong,classic,,
favored,occasionally,strong,classic,sometimes,
favored,sadly,strong,classic,,
favored,endure endured endures enduring,strong,classic,,
favored,affection affections,strong,classic,,
favored,depart departed departing departs,strong,classic,leave,
favored,boast boasted boasting boasts,strong,classic,,
favored,notably,strong,classic,,
favored,hub hubs,strong,classic,center,
favored,frequently,strong,classic,often,
favored,advocate advocated advocates advocating,strong,classic,support,
favored,thrill thrilled thrilling thrills,strong,classic,,
favored,everyday,strong,classic,,
favored,gaze gazed gazes gazing,strong,classic,,
favored,fantastic,strong,classic,great,
favored,honestly,strong,classic,really,
favored,similarly,strong,classic,,
favored,consistently,strong,classic,,
favored,uncover uncovered uncovering uncovers,strong,classic,find,
favored,truly,strong,classic,really,
favored,harsh harsher harshest,strong,classic,,
favored,genuine,strong,classic,real true,
favored,unexpected,strong,classic,,
favored,embrace embraced embraces embracing,strong,classic,,
favored,renowned,strong,classic,famous,
favored,secure secured secures securing,strong,classic,find,
favored,consist consisted consisting consists,strong,classic,,
favored,widespread,strong,classic,,
favored,diverse,moderate,classic,,
favored,instance instances,moderate,classic,example,
favored,intense,moderate,classic,,
favored,thrive thrived thrives thriving,moderate,classic,,
favored,boost boosted boosting boosts,moderate,classic,increase,
favored,achievement achievements,moderate,classic,,
favored,aim aimed aiming aims,moderate,classic,hope try,
favored,emphasize emphasized emphasizes emphasizing,moderate,classic,,
favored,originate originated originates originating,moderate,classic,,
favored,shield shielded shielding shields,moderate,classic,protect,
favored,stun stunned stunning stuns,moderate,classic,,
favored,dedicate dedicated dedicates dedicating,moderate,classic,,
favored,heading,moderate,classic,go,
favored,meaningful,moderate,classic,important,
favored,transform transformed transforming transforms,moderate,classic,change,
favored,highlight highlighted highlighting highlights,moderate,classic,,
favored,objective objectives,moderate,classic,goal,
favored,clarify clarified clarifies clarifying,moderate,classic,explain,
favored,grasp grasped grasping grasps,moderate,classic,understand,
favored,reply replied replies replying,moderate,classic,say answer response,
favored,uncertain,moderate,classic,,
favored,eager,moderate,classic,,
favored,outline outlined outlines outlining,moderate,classic,,
favored,typically,moderate,classic,usually,
favored,blend blended blending blends,moderate,classic,mix,
favored,construct constructed constructing constructs,moderate,classic,building,
favored,essential,moderate,classic,,
favored,fade faded fades fading,moderate,classic,,
favored,trait traits,moderate,classic,quality,
favored,enforce enforced enforces enforcing,moderate,classic,,
favored,foster fostered fostering fosters,moderate,classic,,
favored,struggle struggled struggles struggling,moderate,classic,battle try,
favored,update updated updates updating,moderate,classic,,
favored,actively,moderate,classic,,
favored,effectively,moderate,classic,,
favored,encounter encountered encountering encounters,moderate,classic,see,
favored,incorporate incorporated incorporates incorporating,moderate,classic,,
favored,manage managed manages managing,moderate,classic,,
favored,ongoing,moderate,classic,,
favored,reveal revealing reveals,moderate,classic,show,
favored,assert asserted asserting asserts,moderate,classic,claim,
favored,connect connected connecting connects,moderate,classic,,
favored,extra,moderate,classic,additional,
favored,journey journeys,moderate,classic,trip,
favored,crucial,moderate,classic,important,
favored,reality realities,moderate,classic,fact,
favored,traditional,moderate,classic,,
favored,explore explored explores exploring,moderate,classic,,
favored,gather gathered gathers,moderate,classic,,
favored,notable,moderate,classic,,
favored,offer offered offering offers,moderate,classic,have be give,
favored,recognize recognized recognizes recognizing,moderate,classic,understand know,
favored,handle handled handles,moderate,classic,,
favored,unlike,moderate,classic,,
favored,impressive,moderate,classic,,
heirloom,beautiful,,,,
heirloom,afraid,,,,
heirloom,stuff,,,,
heirloom,very,,,,
heirloom,say said saying says,,,,
heirloom,sort sorts,,,,
heirloom,important,,,,
heirloom,problem problems,,,,
heirloom,increase increased increases increasing,,,,
heirloom,lot lots,,,,
heirloom,perhaps,,,,
heirloom,think thinks,,,,
heirloom,fact facts,,,,
heirloom,good,,,,
heirloom,score scored scoring,,,,
heirloom,successful,,,,
heirloom,able,,,,
heirloom,guy guys,,,,
heirloom,huge,,,,
heirloom,there,,,,
heirloom,course courses,,,,
heirloom,nice,,,,
heirloom,number numbers,,,,
heirloom,particular,,,,
heirloom,tell told,,,,
heirloom,money,,,,
heirloom,yes,,,,
heirloom,subject subjects,,,,
heirloom,case cases,,,,
heirloom,special,,,,
heirloom,big,,,,
heirloom,die dies dying,,,,
heirloom,order orders,,,,
heirloom,pretty,,,,
heirloom,kill killing,,,,
heirloom,bad,,,,
heirloom,get getting got gotten,,,,
heirloom,presence,,,,
heirloom,girl girls,,,,
heirloom,person,,,,
heirloom,all,,,,
heirloom,base based,,,,
heirloom,read reading,,,,
heirloom,buy bought,,,,
heirloom,interest interests,,,,
```

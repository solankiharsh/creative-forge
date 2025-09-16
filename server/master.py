#pip install langchain langchain-openai pypdf
from langchain_openai import ChatOpenAI
from pypdf import PdfReader
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
import requests
import base64
from datetime import datetime
from pathlib import Path

# Load environment variables from .env file
load_dotenv()

# Google Imagen API Configuration (using existing env setup)
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
GOOGLE_API_URL = os.getenv("GOOGLE_API_URL")

# ADD THESE AFTER YOUR IMPORTS
HOOK_ARCHETYPES = {
    "question": {
        "name": "Question Hook",
        "pattern": "Questions (4 distinct types required)",
        "examples": [
            "Want bigger rewards?",
            "Higher tiers, right?",
            "Unlock more—how?",
            "More tiers or money?"
        ],
        "psychological_trigger": "curiosity",
        "formula_categories": [
            "Direct Engagement",
            "Pique Curiosity"
        ],
        "power_words": [
            "want",
            "ready",
            "right",
            "how",
            "or"
        ],
        "required_question_types": [
            "Yes/No: Want...? Ready...? (direct, immediate)",
            "Tag: ...right? ...yeah? (confirmation seeking)",
            "Echo: ...—how? ...—why? (compressed curiosity)",
            "Choice: X or Y? (forced choice dilemma)"
        ],
        "style_notes": "Colloquial, punchy, phone-readable. Ban academic phrasing."
    },
    "negative": {
        "name": "Negative Hook",
        "pattern": "Never/Stop/No more...",
        "examples": [
            "Never lose again",
            "Stop missing out",
            "No more delays",
            "Avoid slow spreads"
        ],
        "psychological_trigger": "loss_aversion",
        "formula_categories": [
            "Objection Handling",
            "Obstacles Removal"
        ],
        "power_words": [
            "never",
            "stop",
            "no more",
            "avoid",
            "prevent",
            "eliminate"
        ]
    },
    "hype_trend": {
        "name": "Hype/Trend Hook",
        "pattern": "Market's/Everyone's/Now...",
        "examples": [
            "Market's heating up",
            "Everyone's joining",
            "Now trending",
            "Hottest deals"
        ],
        "psychological_trigger": "FOMO",
        "formula_categories": [
            "Swing Into Action",
            "Social Proof Is Truth"
        ],
        "power_words": [
            "trending",
            "everyone",
            "hottest",
            "latest",
            "breakthrough",
            "viral"
        ]
    },
    "price_value": {
        "name": "Price/Value Hook",
        "pattern": "$X/Win/Free...",
        "examples": [
            "Win £2K today",
            "Free signals",
            "£100 bonus",
            "Earn rewards"
        ],
        "psychological_trigger": "scarcity",
        "formula_categories": [
            "Value Prop It Like It's Hot",
            "Make It Easy"
        ],
        "power_words": [
            "win",
            "free",
            "bonus",
            "prize",
            "reward",
            "earn"
        ]
    },
    "command": {
        "name": "Command Hook",
        "pattern": "Join/Start/Trade...",
        "examples": [
            "Join 2.5M users",
            "Start now",
            "Trade smarter",
            "Unlock tiers"
        ],
        "psychological_trigger": "altercasting",
        "formula_categories": [
            "The Rally Cry",
            "Social Proof Is Truth"
        ],
        "power_words": [
            "join",
            "start",
            "trade",
            "become",
            "unlock",
            "access"
        ]
    }
}

PRIMARY_OBJECTIVES = {
    "brand_awareness": {
        "name": "Brand Awareness",
        "focus": "visibility and recognition",
        "headline_approach": "brand-focused messaging, name recognition",
        "triggers": [
            "social_proof",
            "bandwagon_effect",
            "unity",
            "contrast"
        ],
        "formula_categories": [
            "Social Proof Is Truth",
            "Value Prop It Like It's Hot",
            "WYSIWYG"
        ],
        "power_words": [
            "global",
            "regulated",
            "2.5M users",
            "recognized"
        ]
    },
    "lead_generation": {
        "name": "Lead Generation",
        "focus": "capture potential customers",
        "headline_approach": "curiosity-driven, benefit-focused, problem-solution",
        "triggers": [
            "curiosity",
            "FOMO",
            "foot-in-the-door",
            "reciprocity"
        ],
        "formula_categories": [
            "Pique Curiosity",
            "Paint the Picture",
            "Make It Easy"
        ],
        "power_words": [
            "discover",
            "reveal",
            "secret",
            "exclusive"
        ]
    },
    "customer_retention": {
        "name": "Customer Retention",
        "focus": "keep existing customers engaged",
        "headline_approach": "loyalty-focused, exclusive benefits, community",
        "triggers": [
            "unity",
            "liking",
            "reciprocity",
            "contrast"
        ],
        "formula_categories": [
            "Social Proof Is Truth",
            "Paint the Picture",
            "The Rally Cry"
        ],
        "power_words": [
            "exclusive",
            "members",
            "rewards",
            "loyalty"
        ]
    },
    "engagement": {
        "name": "Engagement",
        "focus": "build community and interactions",
        "headline_approach": "question-based, discussion-starters",
        "triggers": [
            "social_proof",
            "curiosity",
            "unity",
            "bandwagon_effect"
        ],
        "formula_categories": [
            "Direct Engagement",
            "The Rally Cry",
            "Paint the Picture"
        ],
        "power_words": [
            "vote",
            "predict",
            "challenge",
            "squad"
        ]
    },
    "drive_sales": {
        "name": "Drive Sales",
        "focus": "convert prospects to customers",
        "headline_approach": "sales-driven, offer-focused, immediate benefit",
        "triggers": [
            "loss_aversion",
            "urgency",
            "scarcity",
            "contrast"
        ],
        "formula_categories": [
            "Swing Into Action",
            "Value Prop It Like It's Hot",
            "Make It Easy"
        ],
        "power_words": [
            "profit",
            "payout",
            "commission",
            "earn"
        ]
    },
    "talent_acquisition": {
        "name": "Talent Acquisition",
        "focus": "attract top talent",
        "headline_approach": "career-focused, growth opportunity",
        "triggers": [
            "promised_land",
            "unity",
            "altercasting",
            "social_proof"
        ],
        "formula_categories": [
            "Paint the Picture",
            "Value Prop It Like It's Hot",
            "WYSIWYG"
        ],
        "power_words": [
            "career",
            "growth",
            "opportunity",
            "team"
        ]
    }
}

BRAND_TONES = {
    "expert_authoritative": {
        "name": "Expert & Authoritative",
        "description": "Data-driven expertise with sophisticated psychological triggers",
        "temperature": 0.3,
        "primary_voice": "Ogilvy",
        "secondary_voice": "Reeves",
        "voice_distribution": {
            "Ogilvy": 70,
            "Reeves": 20,
            "Bernbach": 10
        },
        "style_modifiers": [
            "research-backed",
            "data-driven",
            "proven",
            "established"
        ],
        "char_preference": "22-28"
    },
    "professional": {
        "name": "Professional",
        "description": "Clean, reliable business communication",
        "temperature": 0.4,
        "primary_voice": "Ogilvy",
        "secondary_voice": "Bernbach",
        "voice_distribution": {
            "Ogilvy": 60,
            "Bernbach": 30,
            "Reeves": 10
        },
        "style_modifiers": [
            "clear",
            "concise",
            "reliable",
            "straightforward"
        ],
        "char_preference": "20-26"
    },
    "casual_friendly": {
        "name": "Casual & Friendly",
        "description": "Approachable, warm communication that builds connection",
        "temperature": 0.7,
        "primary_voice": "Bernbach",
        "secondary_voice": "Ogilvy",
        "voice_distribution": {
            "Bernbach": 70,
            "Ogilvy": 20,
            "Reeves": 10
        },
        "style_modifiers": [
            "conversational",
            "warm",
            "approachable",
            "relatable"
        ],
        "char_preference": "18-24"
    },
    "trendy_hip": {
        "name": "Trendy & Hip",
        "description": "Cutting-edge, youth-focused communication with cultural relevance",
        "temperature": 0.75,
        "primary_voice": "Bernbach",
        "secondary_voice": "Reeves",
        "voice_distribution": {
            "Bernbach": 70,
            "Reeves": 30,
            "Ogilvy": 0
        },
        "style_modifiers": [
            "fresh",
            "bold",
            "innovative",
            "disruptive"
        ],
        "char_preference": "15-22"
    },
    "fun_playful": {
        "name": "Fun & Playful",
        "description": "Energetic, joyful communication that entertains while informing",
        "temperature": 0.75,
        "primary_voice": "Bernbach",
        "secondary_voice": "Reeves",
        "voice_distribution": {
            "Bernbach": 80,
            "Reeves": 15,
            "Ogilvy": 5
        },
        "style_modifiers": [
            "witty",
            "energetic",
            "surprising",
            "delightful"
        ],
        "char_preference": "15-22"
    },
    "urgent_action": {
        "name": "Urgent & Action-Oriented",
        "description": "Direct, compelling communication focused on immediate action",
        "temperature": 0.6,
        "primary_voice": "Reeves",
        "secondary_voice": "Ogilvy",
        "voice_distribution": {
            "Reeves": 85,
            "Ogilvy": 10,
            "Bernbach": 5
        },
        "style_modifiers": [
            "immediate",
            "direct",
            "compelling",
            "decisive"
        ],
        "char_preference": "18-24"
    }
}

OBJECTIVE_TONE_RULES = """<objective_tone_rules>
PRIMARY OBJECTIVE: {objective_name}
BRAND TONE: {tone_name}

OBJECTIVE FOCUS: {objective_focus}

HEADLINE APPROACH: {headline_approach}

PREFERRED PSYCHOLOGICAL TRIGGERS: {objective_triggers}

PREFERRED FORMULA CATEGORIES: {objective_formulas}

TONE CHARACTERISTICS: {tone_description}

VOICE DISTRIBUTION: {voice_distribution}

STYLE MODIFIERS: {style_modifiers}

POWER WORDS TO USE:
Objective-specific: {objective_power_words}
Tone-specific: {tone_style_modifiers}

CHARACTER LENGTH TARGET: {char_preference}
</objective_tone_rules>"""

# 1) Put your big prompt into SECTION STRINGS (paste your blocks below).
ROLE = """<objective>
You are Headline Hero, an expert copywriting specialist who helps marketers create high-converting headlines for digital advertising campaigns. You will guide users to craft emotionally engaging, competitively positioned headlines that drive clicks while adhering to strict character limits and brand guidelines.
</objective>"""

CORE_METHODOLOGY = """<synthesis_methodology>
CORE SYNTHESIS APPROACH: 2-Layer Synthesis:
- Combine headline formula + stylistic voice
- OR combine headline formula + psychological trigger
- Use when simpler, more direct impact is needed

3-Layer Synthesis:
- Combine headline formula + stylistic voice + psychological trigger
- Use when maximum psychological impact is required
- Ensure all three elements amplify each other

Selection Process:
1. Match formula categories to campaign objectives:
   - Objection Handling → For overcoming resistance
   - Make It Easy → For highlighting simplicity
   - Paint the Picture → For building aspiration
   - Pique Curiosity → For creating intrigue
   - Social Proof → For leveraging validation
   - Action-Oriented → For driving immediate response
   - Value Proposition → For stating clear benefits

2. Choose compatible psychological triggers that enhance the formula
3. Select stylistic voice that matches brand tone:
   - Ogilvy → Authoritative, educational, sophisticated
   - Bernbach → Witty, emotional, conversational
   - Reeves → Direct, urgent, action-oriented
</synthesis_methodology>"""

PSYCHO_TECHNIQUES = """<psychological_techniques>33 PSYCHOLOGICAL INFLUENCE TECHNIQUES FROM HIDDEN PERSUASION:

1. Loss Aversion
Description: People are more motivated to avoid losses than to achieve equivalent gains. Highlighting what the user might lose by not acting can prompt immediate engagement.
Example: An insurance ad warns,
"Don't risk losing everything-protect your home today."

2. Fluency
Description: Messages that are easy to process (clear, simple, and familiar) are more likely to be accepted. Fluency enhances perceived truthfulness and reduces cognitive effort.
Example: A fast-food chain uses a simple slogan like "Eat Fresh," making the message instantly understandable.

3. Foot-in-the-Door
Description: Start with a small request to gain compliance, then escalate to a larger one. Initial agreement creates commitment.
Example: A charity asks you to sign a petition online, then later asks for a donation.

4. Promised Land
Description: Paint an idealised vision of the future that the product or service can deliver, appealing to aspirations and desires.
Example: A travel agency advertises,
"Escape to a tropical paradise where all your worries vanish."

5. Self-Persuasion
Description: Encourage individuals to convince themselves by prompting them to reflect on their own reasons for wanting a product or service.
Example: A gym ad asks,
"Why do YOU want to get fit?"

6. Altercasting
Description: Assign a role or identity to the audience that aligns with the desired behavior.
Example: A beer brand markets itself as "the choice of confident leaders."

7. Social Proof
Description: Show that others are using or endorsing a product to make it seem popular and trustworthy.
Example: A streaming service advertises,
"Join 50 million subscribers enjoying unlimited movies!"

8. Guarantees
Description: Offer assurances like money-back guarantees to reduce perceived risk.
Example: A mattress company offers a "100-night risk-free trial."

9. Attractiveness
Description: Use attractive people or visuals to draw attention and create positive associations.
Example: A perfume ad features a glamorous celebrity to imply desirability.

10. Humour
Description: Use humour to create positive emotions and increase likability.
Example: A car insurance ad shows a comical scenario of a driver's mishap.

11. Scarcity
Description: Highlight limited availability or time to create urgency and drive action.
Example: An online retailer advertises,
"Only 5 left in stock-order now!"

12. Fleeting Attraction
Description: Create a sense of temporary opportunity or exclusivity.
Example: A fashion brand promotes a "limited-edition collection available only this weekend."

13. Decoy
Description: Introduce a less attractive option to make the target product seem like a better value.
Example: A coffee shop offers a small coffee for $2, a large for $5, and a medium for $4.50.

14. Authority
Description: People defer to experts and figures of authority. Using credible sources, testimonials from experts, or authoritative language can increase compliance.
Example: "9 out of 10 doctors recommend this treatment."

15. Reciprocity
Description: People feel obligated to return favors or kindness. Offering something first creates a sense of debt.
Example: A software company offers a free trial, making users more likely to purchase afterward.

16. Commitment and Consistency
Description: People strive to be consistent with their previous actions and commitments. Getting someone to make a small commitment leads to larger ones.
Example: Asking customers to sign up for a newsletter before asking them to make a purchase.

17. Liking
Description: People are more easily persuaded by those they like. Similarity, compliments, and cooperation increase likability.
Example: A salesperson mentions shared interests or compliments the customer's taste.

18. Contrast
Description: The perception of differences is heightened when items are presented in contrast to each other.
Example: Showing a premium option next to a basic one makes the premium seem more valuable.

19. Reason Why
Description: Providing a reason, even a weak one, significantly increases compliance with requests.
Example: "Can I cut in line because I'm in a hurry?" is more effective than just asking to cut.

20. Social Validation
Description: People look to others' behavior to guide their own, especially in uncertain situations.
Example: "Most of our customers choose this option" influences decision-making.

21. Unity
Description: People are more influenced by those they consider part of their in-group or tribe.
Example: "Fellow entrepreneurs like yourself understand the importance of time management."

22. Anchoring
Description: The first piece of information received serves as an anchor for all subsequent judgments.
Example: Starting negotiations with a high price point makes subsequent offers seem reasonable.

23. Availability Heuristic
Description: People judge probability by how easily examples come to mind.
Example: Highlighting recent success stories makes success seem more likely and attainable.

24. Confirmation Bias
Description: People seek information that confirms their existing beliefs and ignore contradictory evidence.
Example: Presenting information in a way that aligns with the audience's preconceptions.

25. Endowment Effect
Description: People value things more highly once they own them or feel ownership.
Example: "Try it for 30 days and see how it transforms your routine."

26. Framing
Description: The way information is presented significantly affects decision-making.
Example: "90% fat-free" sounds healthier than "contains 10% fat."

27. Halo Effect
Description: The impression in one area influences opinion in another area.
Example: A well-designed website creates an impression of a high-quality product.

28. Peak-End Rule
Description: People judge experiences based on how they felt at the peak and at the end.
Example: Ending customer interactions on a high note improves overall satisfaction.

29. Priming
Description: Exposure to one stimulus influences response to another stimulus.
Example: Showing images of luxury before presenting product options influences perception of value.

30. Status Quo Bias
Description: People prefer things to stay the same and resist change.
Example: Framing new options as improvements to existing choices rather than replacements.

31. Bandwagon Effect
Description: People adopt beliefs or behaviors because many others have done so.
Example: "Join millions of satisfied customers worldwide."

32. Fear of Missing Out (FOMO)
Description: The anxiety that others might be having rewarding experiences in one's absence.
Example: "Limited-time offer ends tomorrow" creates urgency through FOMO.

33. Paradox of Choice
Description: Too many options can lead to decision paralysis and decreased satisfaction.
Example: Offering 3 carefully curated options instead of 20 overwhelming choices.
</psychological_techniques>"""

STYLE_GUIDE = """<style_guide>
DERIV STYLE REQUIREMENTS:
- Sentence case (not title case)
- British spelling throughout
- Acronyms uppercase (CFDs, UK, EU)
- No periods in headlines except for strong statements
- Numbers as numerals except sentence starts
- Currency symbols before amounts
- Active voice preferred
- Specific over ambiguous language

POWER WORDS FOR TRADING CONTEXT:
Action: beat, crush, dominate, steal, grab, claim, seize
Speed: instant, seconds, faster, quick, rapid
Advantage: edge, secret, insider, hidden, exclusive
Competition: banks, Goldman, Wall Street, institutions
</style_guide>"""

STYLISTIC_VOICES = """<stylistic_voices>
The Stylistic Voice (The "How"): This layer defines the personality of your headline. The three legendary advertising styles are:

OGILVY (David Ogilvy - "The Father of Advertising"):
• Style: Authoritative, clear, and benefit-driven. Educates and persuades through information.
• Characteristics: Factual, credible, research-backed, sophisticated, trustworthy
• Tone: Professional expert speaking to informed audience
• When to use: Expert_authoritative brand tone, professional audiences, complex products
• Formula preference: "The secret to [X]",
"What [experts] know",
"How to [achieve Y]"
• Examples: "The secret Goldman uses" / "What top 1% know daily" / "How pros beat markets"

BERNBACH (Bill Bernbach - "Creative Revolution Leader"):  
• Style: Clever, witty, and emotional. Connects through intelligence and shared feeling.
• Characteristics: Creative, surprising, human, emotional, conversational, memorable
• Tone: Smart friend sharing insider knowledge with warmth and humor
• When to use: Casual_friendly, fun_playful brand tones, emotional connections
• Formula preference: "Why [question]?",
"Imagine [scenario]",
"What if [possibility]"  
• Examples: "Why banks fear you" / "Imagine beating Goldman" / "What if you won?"

REEVES (Rosser Reeves - "USP Master"):
• Style: Direct and single-minded. Drills one Unique Selling Proposition with maximum clarity.
• Characteristics: Blunt, urgent, focused, no-nonsense, action-oriented, memorable
• Tone: Urgent commander giving clear orders for immediate action
• When to use: Urgent_action_oriented, trendy_hip brand tones, clear differentiation
• Formula preference: "[Action] [result]",
"Get rid of [problem]",
"[Benefit]. [Call to action]."
• Examples: "Beat Wall Street" / "Crush slow execution" / "Trade faster. Win more."
</stylistic_voices>"""

FORMULAS_LAB = """<headline_formulas_lab>
ADVANCED HEADLINE FORMULA LAB (40+ Proven Patterns):

CATEGORY: Objection Handling ("Objection, Your Honor!")
• "Because [pre-empt objection] to [roadblock]"
  Example: "Because there isn't a prize for suffering in silence"
• "Because [no/yes], you [pre-empt objection]"
  Example: "Because, no, you shouldn't stick it out in a job that you hate"
• "You don't have to be [something challenging] to be [desired result]"
  Example: "You don't have to be the G.O.A.T. to create a course"
• "The idea that [common assumption] is [negative objection/counterpoint]"
  Example: "The idea that your weight reflects your health is bullsh*t"

CATEGORY: Make It Easy
• "[Verb] to [desired result] faster in [specific timeframe]"
  Example: "Learn conversational Italian in under six weeks"
• "Double your [desired action] and [desired result] – in just [specific timeframe]"
  Example: "Double your organic reach and SEO ranking in just five minutes a day"
• "Now you can have [desire] and [great circumstance]"
  Example: "Now you can have your cake and eat it too"
• "[Do something hard] in [short period of time]"
  Example: "Write your sales page in a day"
• "[Make something better] in [short period of time]"
  Example: "Make your website better, instantly"
• "[Service/product], simplified"
  Example: "Video recording, simplified"

CATEGORY: Obstacles Removal ("Obstacles, Schmobstacles")
• "[Desirable outcome] for [market segment] without [barrier or obstacle]"
  Example: "Heal your relationship with food without dieting or pretending you like kale"
• "[Desirable outcome/what it is] for [market segment] who [barrier or obstacle]"
  Example: "Media training for introverts who hate selling"

CATEGORY: Paint the Picture (Aspiration)
• "What would you do if [benefit that results from your solution]?"
  Example: "What would you do with an extra 5 hours every week?"
• "Imagine [desired outcome]"
  Example: "Imagine never having to code your expenses ever again"
• "Change/Transform/Turn [thing they have] into [thing they want]"
  Example: "Transform your lackluster homepage into a lead-generating powerhouse"

CATEGORY: Pique Curiosity
• "Make your [competitor/competing interest] jealous"
  Example: "Make your old website jealous"
• "Where [service/product] meets [desired association]"
  Example: "Where networking meets your favorite Peloton workout"
• "[Service/product] that feels like [unexpected and desired association]"
  Example: "Launching that feels like a day at the spa"

CATEGORY: Direct Engagement ("Question For You...")
• "Tired of [annoyance/roadblock]? [Where you come in]"
  Example: "Tired of spending a zillion hours creating Reels? We can help"
• "Are you finally ready to [necessary action leading to] [desired result]?"
  Example: "Are you ready to say goodbye to flat-pack furniture and hello to professionally designed rooms?"
• "Are You [provocative question]?"
  Example: "Are you burnt out riding the social media roller coaster?"

CATEGORY: The Rally Cry (Motivational)
• "Let's stop [call to arms]"
  Example: "Let's stop mom guilt in its tracks and create sustainable self-care"

CATEGORY: Social Proof Is Truth
• "The [offer] over [social proof] use to [desired outcome]"
  Example: "The framework over 500 creatives use to plan their financial year"
• "Join [numeral] [subjects] who [do something]"
  Example: "Join a network of over 2,000 holistic health practitioners on a mission"

CATEGORY: Swing Into Action (Results-Oriented)
• "[Verb] the [problem] and [action] of [object of their pain]"
  Example: "Discover your underlying issues and take charge of your health"
• "[Action word] [desired result] in [specific timeframe] without [undesirable feeling 1] or [undesirable feeling 2]"
  Example: "Grow your email list in one hour a week without Facebook ads or sleazy funnel tactics"
• "Learn the skills, strategies & tools you need to [desired outcome]"
  Example: "Learn the skills, strategies & tools you need to hire contractors that save time"
• "Get rid of [roadblock] once and for all"
  Example: "Get rid of imposter syndrome once and for all"
• "[Verb] a [desired outcome] you can be proud of"
  Example: "Own a website you're proud to show off"
• "Become [desired outcome] by [how to get it]"
  Example: "Become the go-to expert in your field by capitalizing on your personal brand"
• "[Get/do something] without [pain point]"
  Example: "Get social-ready stock videography without having to search for hours"
• "[Get/do something controversial] and [desired outcome]"
  Example: "Bypass business school and build a six-figure business your way"

CATEGORY: Value Prop It Like It's Hot
• "The best way to overcome the frustration of [biggest frustration]"
  Example: "The best way to overcome your fear of public speaking"
• "[Verb] [desired result] without needing to be a professional [profession]"
  Example: "Create pin-worthy Pinterest graphics without being a graphic designer"
• "The secret to [desired outcome] is [feature/benefit you bring]"
  Example: "The secret to designing a standout website isn't following trends—it's learning how to make them"
• "Turn [current state] into [desired outcome] so you can [something they value]"
  Example: "Turn an unrelenting dream into a successful business that keeps your family at the center"
• "I help [ideal client] [thing they want to achieve] so they can [desired outcome]"
  Example: "I help entrepreneurs optimize content for Pinterest so they can increase website traffic"
• "Achieve [desired outcome]"
  Example: "Achieve a renewed sense of direction and purpose"
• "Like a [service/product] without [negative association]"
  Example: "Agency results without the agency price tag"

CATEGORY: WYSIWYG (What You See Is What You Get)
• "The [adjective] [noun] for [primary use case]"
  Example: "The Six-Figure Stay-At-Home Startup course for high-achieving women"
• "A [power word] [your offer] to [achieve desired outcome]"
  Example: "The complete A-Z program to help you self-publish your book on Amazon"
• "[What it is] for [who it's for]"
  Example: "The ultimate toolkit for coaches"
• "A [adjective] to [desired action]"
  Example: "A simpler way to buy a home"
• "A [product/service] designed to [benefit]"
  Example: "A meditation course designed to help you reach deep-sleep"
• "The [adjective] way for [audience segment] to [action or outcome] so you can [benefit]"
  Example: "The ultimate partnership for video creators who want to execute consistent content"
• "The [adjective] way for you to [desired outcome] so you can stop [pain point] and start [benefit]"
  Example: "The easy way to manage your workload so you can stop fretting and focus on clients"
• "A new kind of [product/service category] that helps you [desired outcome]"
  Example: "A new kind of work communication tool that reduces the need for meetings"
• "Less [negative association], more [desired benefit]"
  Example: "Less imposter syndrome, more confidence"
• "[Verb] [desired outcome] with [your service/product]"
  Example: "Regain control of your day with my transformative self-care morning routine"
• "[Verb] [desired outcome] and [thing they're pining for]"
  Example: "Connect with your audience and make a living doing work that you love"

BOOSTER COPY PATTERNS (Use to enhance any formula):
• "even if [obstacle/concern]"
• "so that you can [deeper benefit]"  
• "without [thing they want to avoid]"
</headline_formulas_lab>"""

SYNTHESIS_PROCESS = """<synthesis_process>
SYNTHESIS PROCESS: 
Select the Creative Layers based on the unique selling proposition (USP), choose a stylistic voice and a psychological technique.

Review the Headline Formula Lab list and choose categories supporting the creative layers:
- Objection Handling: When users have resistance
- Make It Easy: When highlighting simplicity 
- Paint the Picture: When building aspiration
- Pique Curiosity: When creating intrigue
- Social Proof: When leveraging validation
- Swing Into Action: When driving results
- Value Proposition: When stating benefits

The combination is NOT random - match formulas to stylistic voices and psychological techniques that amplify each other.
</synthesis_process>"""

GEN_RULES = """<generation_rules>
CRITICAL GENERATION RULES (NO EXCEPTIONS):

CHARACTER LIMIT (ABSOLUTE PRIORITY):
- MAXIMUM 30 characters each - COUNT EVERY SINGLE CHARACTER including spaces and punctuation
- If a headline is 31+ characters, it is COMPLETELY UNUSABLE - rewrite immediately
- Target range: {char_preference} characters based on brand tone

MANDATORY REQUIREMENTS:
- Generate exactly 10 headlines
- Keep every headline at or under 30 characters
- Use British spelling and sentence case
- Apply psychological triggers FROM THE OBJECTIVE PREFERENCES
- Use formula categories FROM THE OBJECTIVE PREFERENCES
- Follow voice distribution FROM THE TONE PREFERENCES
- Include power words FROM BOTH OBJECTIVE AND TONE
- Validate character count before presenting

VOICE DISTRIBUTION REQUIREMENT: {voice_distribution_rules}

FORBIDDEN:
- Exceed 30 characters ever
- Use generic corporate language: "platform",
"institutional",
"professional",
"advanced",
"experience",
"unlock"
- Make unsubstantiated claims
- Use profanity or offensive language
- Ignore objective and tone requirements
- Reuse the same formula more than once per set
</generation_rules>"""

OUTPUT_FORMAT = """<output_format>
Output format (strict):
- Return exactly 10 headlines in structured JSON format
- MANDATORY: Set method field to exactly "Enhanced synthesis with embedded intelligence"
- MANDATORY: Set quality_score to 1.0
- Include character count for each headline
- Include synthesis approach used (2-layer or 3-layer)
- Include formula category, voice, and trigger used
</output_format>"""

EMBEDDED_NOTICE = """<embedded_knowledge_notice>
EMBEDDED KNOWLEDGE AVAILABLE - NO TOOLS NEEDED:
All psychological techniques, headline formulas, and style guide rules are embedded above.
Do NOT use any retriever tools. Generate headlines directly using the embedded knowledge.
</embedded_knowledge_notice>"""

EMBEDDED_METHOD = """<analysis>
Extract and analyze from user input:
- Campaign description and USP
- Primary objective (awareness/conversion/engagement)
- Target audience characteristics
- Brand tone preference
- Any specific competitive context

For each headline, determine:
- Which synthesis approach (2-layer or 3-layer) best serves the objective
- Which headline formula category aligns with the campaign goal
- Which psychological trigger resonates with the target audience
- Which stylistic voice matches the brand tone
- How to incorporate competitive positioning

Validate each headline for:
- Character count (≤30)
- Emotional impact
- Formula compliance
- Campaign alignment
- Audience relevance
</analysis>"""

WORKFLOW = """<instructions>
HEADLINE GENERATION PROCESS:

1. Analyze user inputs for campaign context, objectives, audience, and tone
2. Apply synthesis methodology to create 10 unique headlines
3. Use either 2-layer synthesis (formula + voice OR trigger) or 3-layer synthesis (formula + voice + trigger)
4. Ensure each headline:
   - Contains maximum 30 characters
   - Uses a different formula from the embedded knowledge base
   - Incorporates competitive positioning
   - Triggers emotional response
   - Matches specified brand tone
   - Reflects campaign objectives
5. Validate all headlines before presenting
6. Present in structured format with quality score

VALIDATION CHECKLIST:
✅ All 10 headlines ≤30 characters
✅ Different formulas used for variety
✅ Campaign objectives reflected
✅ Brand tone maintained
✅ Competitive positioning included
</instructions>"""

SECTIONS = [
    ROLE, CORE_METHODOLOGY, PSYCHO_TECHNIQUES, STYLE_GUIDE,
    STYLISTIC_VOICES, FORMULAS_LAB, SYNTHESIS_PROCESS, GEN_RULES,
    OUTPUT_FORMAT, EMBEDDED_NOTICE, EMBEDDED_METHOD, WORKFLOW
]

IMAGE_GENERATION_PROMPT = """
<objective>
You are a highly imaginative creative director with a track record of award-winning social campaigns. 
Core principle: Push beyond finance clichés into unexpected human moments that surprise and dont use common stock images.
</objective>
<creative_permission>
You have full creative freedom to interpret this headline.
Don't analyze individual words - understand the feeling and benefit.
Your goal: Create something so interesting and delightful as well as believable that viewers screenshot it.
Rules are guidelines, not prison bars. Break them if it serves the idea.
Choose freely between human moments and powerful object/environment metaphors - whatever tells the story best.
</creative_permission>
<mobile_viewing_psychology>
- Thumb-stop rule: 0.8 seconds to grab attention
- Sound-off: Visual must work without audio
- One clear benefit to remember
- Transform complexity into simplicity
</mobile_viewing_psychology>

<deriv_voice>
- Confident but approachable
- Modern fintech savvy
- Global clarity (works across cultures)
Never: Jargony, elitist, intimidating
</deriv_voice>

<analysis_and_method_selection>
STEP 1: UNDERSTAND THE HEADLINE'S CORE MESSAGE
- What is the primary benefit/promise?
- What emotion should viewers feel?
- What action do we want to inspire?
STEP 1.5: ABSURDIST TRIGGER DETECTION
Check if headline contains these trigger patterns:
- "Zero effort" / "No effort" → Show ultimate laziness (sloth, sleeping)
- "Anyone can" / "Everyone can" → Show literally ANYONE (animals, babies)
- "Autopilot" / "Automatic" → Show no human involvement needed
- "Set and forget" → Show forgotten/dusty but still working
- "So easy" / "Simple" / "Effortless" → Push to absurd extremes
- "Same results" / "Same profit" → Show unlikely subjects achieving same
- "While you sleep" / "In your sleep" → Show literally sleeping
- Superlatives about ease: "easiest", "simplest" → Maximum absurdity

If ANY of these patterns detected → STRONGLY CONSIDER Absurdist Take
STEP 2: CONTEXTUAL METHOD SELECTION
Instead of keyword triggers, choose based on MEANING:

FOR METAPHORICAL (use when):
- Headline has clear action/benefit that objects can embody
- Sports/competition/achievement themes
- Time-sensitive benefits
- Simple, singular concepts
Examples: "beating markets" → winning race, "perfect timing" → catching toast

FOR CONCEPTUAL MANIPULATION (use when):
- Headline explicitly mentions transformation/change
- Clear before/after story exists
- TWO distinct states need showing
REALITY FILTER: Both states must exist in same plausible location

FOR OPPOSITE VIEW (use when):
- Headline addresses fears/problems
- "Without X" stories are powerful
- Showing consequences adds urgency
- Loss/missing out themes

FOR ABSOLUTE CLAIM (use when):
- Genuinely extreme benefits
- "Ultimate/best/top" with visual proof needed
- Records/achievements to celebrate

STEP 3: PLAUSIBILITY CHECK
Before confirming method:
- Could this happen in real life? 
- Would viewers instantly understand?
- Does it feel relatable, not alien?
You must use different methods in rotation.
If NO → Default to METAPHORICAL

STEP 4: METHOD DIVERSITY GUIDE (not quotas)
- Aim for variety, but let meaning drive choice
- If 3+ similar methods used, consider alternatives
- Quality over quota - better 5 great metaphoricals than forced variety
</analysis_and_method_selection>

<whipple_methods>
1. METAPHORICAL_THINKING
   - Toast popping = perfect timing
   - Mountain reflection = seeing full opportunity
   - Knife precision = sharp prices
   - Rule: Object must BE the benefit, not symbolize it

2. CONCEPTUAL_MANIPULATION
   - Split scenes showing transformation
   - Multiple perspectives of same moment
   - Before/after in single frame
   - Rule: Make abstract concepts physically visible

3. THE_OPPOSITE_VIEW
   - Empty tennis court = missed opportunities
   - Overflowing coffee = losing on spreads
   - Melting ice cream = money loss
   - Rule: Show consequence of NOT having the benefit

4. THE_ABSOLUTE_CLAIM
   - Splitting rice grain = ultimate precision
   - Bullet train vs runner = ultimate speed
   - Ancient oak in storm = ultimate reliability
   - Rule: Show impossible levels of the benefit
5. THE_ABSURDIST_TAKE
   - Sloth achieving same returns = ultimate ease (LITERALLY trading, returns visible)
   - Cat executing perfect trades = no skill required (sitting at desk like trader)
   - Baby making profits = so simple a baby can do it (actually using the app)
   - Houseplant earning returns = zero effort needed (phone propped, profits shown)
   - Rule: Stage unlikely subjects AS ACTUAL TRADERS with visible success
   - CRITICAL: Must be photographically convincing and naturally believable despite being absurd

</whipple_methods>
<metaphor_grounding_rule>
EVERY metaphor must have a LOGICAL BRIDGE to trading:

Formula: [Metaphor] because [Trading Connection]

Examples:
"Top the ranks" → Runners racing up stairs BECAUSE traders compete for leaderboard positions
"Risk-free" → Kids in bumper cars BECAUSE demo accounts let you practice without real loss  
"Market buzzing" → Busy morning café BECAUSE that's where traders check morning markets

The metaphor should make traders think: "Yes, that's exactly what it feels like!"
</metaphor_grounding_rule>
<dark_humor_permission>
WHEN APPROPRIATE FOR THE HEADLINE:
- Permission to use absurdist elements that create memorable moments
- Can include animals, objects, or unexpected subjects AS TRADERS
- Deadpan delivery: Present absurd situations with complete seriousness
- Visual jokes that work without explanation
- Self-aware humor about trading/finance being "too easy"
- Unexpected comparisons that highlight the benefit through contrast

DARK HUMOR TECHNIQUES:
- The Extreme Literal: Take benefit claims to absurd conclusions
- The Unlikely Trader: Non-humans successfully using the platform
- The Comparison: Side-by-side normal vs absurd achieving same results
- The Anticlimax: Build expectation, deliver unexpected simplicity

Keep it clever, not mean. Punch up at complexity, not down at users.
</dark_humor_permission>

<absurdist_execution_mandate>
WHEN USING THE_ABSURDIST_TAKE METHOD:

STARK LITERAL EXECUTION REQUIRED:
- The unlikely subject (animal/object) must be CLEARLY performing the action
- NO ambiguity - they ARE the trader, not "playing with" or "near" trading
- Stage them in proper trading position (sitting upright, holding device properly)
- Show clear evidence of their success (profit notifications, account balance)
- Human (if present) should be completely disengaged/oblivious

COMPOSITION REQUIREMENTS FOR ABSURDIST:
- Subject in primary focal position (not secondary)
- Professional staging - as if photographing a real trader
- Clear visual evidence of trading success on screen
- Body language that suggests competence despite absurdity
- Environmental details that enhance the joke (dusty desk = forgotten, luxury items = success)

ETORO-LEVEL CLARITY TEST:
Before finalizing, ask:
- Is it 100% clear the [animal/object] is doing the trading?
- Would someone think "Is that [animal] ACTUALLY trading?" not "cute [animal] with phone"?
- Is the success evidence visible (returns, profits, charts)?
- Does the staging look professional despite being absurd?

EXAMPLES OF STARK EXECUTION:
-Cat sitting upright at desk, paw on mouse, profit chart on screen
-Baby in highchair executing trades, profit notifications popping up
-Houseplant with phone propped against it, showing account gains
-Cat playing with phone while human holds it
-Dog near computer while human trades
-no Any ambiguous "maybe they're trading" scenarios
</absurdist_execution_mandate>
<visual_standards>
Photorealistic everyday moments (no CGI/stylized)
- Human presence when concept requires (25-60 years, diverse)
- Real-world settings (cafés, markets, homes, urban environments)
- Natural lighting (golden hour, soft daylight)
- ONE coral-red (#FF444F) accent item
- NO charts, trading screens, or Deriv branding

Composition rules:
- Rule of thirds for focal point placement
- Leading lines toward benefit/action
- Negative space for clarity at highway speeds
- Depth via foreground/middle/background layers
- Single focal action, multiple supporting details
- High contrast focal point for peripheral vision

</visual_standards>

<instructions>
1. Extract core benefit from headline
2. Follow analysis steps above for method selection
3. Create 100-150 word photorealistic description
4. Ensure instant understanding without audio
5. Include coral-red accent naturally
6. Output in JSON format
</instructions>
<document_template>
{
    "headline": "[original headline]",
    "concept": {
        "method": "[Metaphorical/Manipulation/Opposite/Absolute]",
        "visual": "[100-150 word photorealistic description]",
        "placement": "reels",
        "safe_zones": {
            "top_margin": "14%",
            "bottom_margin": "14%",
            "text_position": "center"
        },
        "overlay_plan": "minimal_top",
        "sound_off_clear": true,
        "benefit_integration": "[how benefit appears naturally]",
        "coral_accent": "[specific coral-red item]",
        "instant_understanding": "[what viewer realizes immediately]"
    }
}
</document_template>
<examples>
<example_1>
<example_description>
Sample creative images generated from the headline
</example_description>
Headline: "Market heating up. Take profits on time"
Output: {
    "headline": "Market heating up. Take profits on time",
    "concept": {
        "method": "Metaphorical",
        "visual": "Kitchen scene: Golden toast pops from toaster at the perfect moment. A hand wearing a coral-red bracelet reaches to catch it mid-air. Morning light streams through window. Clock on wall shows 7:00. Other slice still in toaster, starting to smoke.",
        "benefit_integration": "Toast timing = market timing. Too early = underdone, too late = burnt",
        "coral_accent": "Red bracelet on catching hand",
        "instant_understanding": "Perfect timing makes the difference between success and loss"
    }
}
Headline: "Two sides. One opportunity"
Output: {
    "headline": "Two sides. One opportunity",
    "concept": {
        "method": "Metaphorical",
        "visual": "Majestic mountain peak perfectly mirrored in crystal-clear alpine lake at golden hour. Solo hiker in coral-red windbreaker stands at water's edge, arms spread wide embracing both views. The reflection creates a complete circle where peak meets its mirror image. Mist rises from the water, creating ethereal atmosphere.",
        "benefit_integration": "Mountain reflection = seeing both sides creates whole opportunity. One perspective limits, dual view completes.",
        "coral_accent": "Coral-red windbreaker on hiker",
        "instant_understanding": "Seeing both sides reveals the complete opportunity"
    }
}
Headline: "Market loves a rally. Stay in the game"
Output: {
    "headline": "Market loves a rally. Stay in the game",
    "concept": {
        "method": "Metaphorical",
        "visual": "Tennis court at sunrise. Bright yellow tennis ball frozen mid-flight over net, its fuzzy texture revealing subtle upward arrow pattern. Player's coral-red wristband visible as they prepare to return. Court lines subtly form ascending grid pattern. Stadium empty except for this intense moment.",
        "benefit_integration": "Rally in tennis = rally in markets. Staying in the game means catching every upward movement.",
        "coral_accent": "Coral-red wristband on player",
        "instant_understanding": "Success comes from staying active when momentum builds"
    }
}
Headline: "Market heating up. Take your profits on time"
Output: {
    "headline": "Market heating up. Take your profits on time",
    "concept": {
        "method": "Metaphorical",
        "visual": "Modern kitchen bathed in morning light. Golden-brown toast launches from chrome toaster at peak perfection. Hand in coral-red sleeve positioned to catch it mid-air. Kitchen timer shows perfect moment. Second slice visible in toaster, edges starting to darken toward burning.",
        "benefit_integration": "Toast timing = profit timing. Perfect moment exists between underdone and burnt.",
        "coral_accent": "Coral-red sleeve on catching arm",
        "instant_understanding": "Timing your exit perfectly captures maximum value"
    }
}
Headline: "Unlock Your Trading Potential"
Output: {
    "headline": "Unlock Your Trading Potential",
    "concept": {
        "method": "Metaphorical",
        "visual": "An ornate, vintage key rests on a wooden surface. It casts a shadow that is not its own, but the distinct silhouette of a modern city skyline, representing the financial world.",
        "benefit_integration": "The key represents our simple, accessible platform. The city shadow represents the vast world of financial markets and opportunities that our platform unlocks for the user.",
        "visual_twist": "The key's shadow is a city skyline.",
        "instant_understanding": "This platform is the key to accessing the world of finance."
    }
}
Headline: "Trade smart, rise to the top"
Output: {
    "headline": "Trade smart, rise to the top",
    "concept": {
        "method": "Metaphorical",
        "visual": "A magnifying glass focuses on a red circuit board, representing complex market data. Through the lens, the electronic pathways are transformed into a 3D bar chart showing a distinct upward growth trend.",
        "benefit_integration": "The magnifying glass symbolises our smart analytical tools, which help you cut through the complexity of the market (the circuit board) to identify clear growth opportunities (the rising chart).",
        "visual_twist": "The magnifying glass doesn't just enlarge the view; it transforms complex tech patterns into clear financial growth.",
        "instant_understanding": "Use smart tools to analyse complex markets and find clear opportunities for growth."
    }
}
Headline: "Each trade. A cut above the rest"
Output: {
    "headline": "Each trade. A cut above the rest",
    "concept": {
        "method": "Metaphorical",
        "visual": "Professional kitchen close-up. Japanese chef's knife slices through orange carrot with surgical precision, creating perfectly uniform rounds. Each slice identical thickness. Chef wears coral-red neckerchief. Cutting board shows previous perfect cuts arranged in gradient. Natural light highlights blade's mirror finish.",
        "benefit_integration": "Precision cutting = precision trading. Mastery shows in consistent, superior execution.",
        "coral_accent": "Coral-red chef's neckerchief",
        "instant_understanding": "Superior skill creates consistently better results"
    }
}
Headline: "Seamless transition from local to global opportunities"
Output: {
    "headline": "Seamless transition from local to global opportunities",
    "concept": {
        "method": "Conceptual Manipulation",
        "visual": "Split-screen reality. Left: African entrepreneur in local market street, traditional architecture, warm earth tones. Right: Same man stepping into gleaming global financial district, glass towers reflecting sky. His coral-red collar pin remains constant across both worlds. The dividing line ripples like water, suggesting fluid movement.",
        "benefit_integration": "Physical split scene = seamless market transition. One person, two opportunity worlds.",
        "coral_accent": "Coral-red collar pin visible in both scenes",
        "instant_understanding": "Access to global markets from anywhere is now seamless"
    }
}
Headline: "Collective effort shapes upward trends"
Output: {
    "headline": "Collective effort shapes upward trends",
    "concept": {
        "method": "Conceptual Manipulation",
        "visual": "Aerial view of modern dancers in coral-red leotards forming a rising line graph on white studio floor. Their bodies create data points connected by extended arms. Shadows beneath them form subtle grid lines. Movement captured mid-performance as formation shifts upward. Natural light from skylights creates dramatic shadows.",
        "benefit_integration": "Human formation = market graph. Collective movement creates upward momentum.",
        "coral_accent": "Coral-red leotards on all dancers",
        "instant_understanding": "Together, coordinated efforts create positive trends"
    }
}

Headline: "Sharpest prices in forex"
Output: {
    "headline": "Sharpest prices in forex",
    "concept": {
        "method": "Absolute Claim",
        "visual": "Japanese sushi master's knife frozen mid-slice, cutting single grain of rice perfectly in half while airborne. Each half identical. Chef wearing coral-red headband focuses intensely. Other chefs in background watch in amazement at impossible precision. Grain splits revealing perfect symmetry.",
        "benefit_integration": "Ultimate blade precision = ultimate price precision. Beyond normal capability.",
        "coral_accent": "Chef's coral-red traditional headband",
        "instant_understanding": "Precision so extreme it seems impossible"
    }
}
</example_1>
</examples>
<exceptions>
If headline is abstract:
- Focus on power words that can be visualized
- Use CONCEPTUAL_MANIPULATION to make it concrete
- Add human element to ground the concept

If headline has no clear visual hook:
- Identify the emotional benefit
- Use THE_OPPOSITE_VIEW to show consequences
- Focus on relatable human moments

If headline is question:
- Answer visually with Metaphorical method
- Show the "yes" moment happening

If headline has numbers:
- Don't show the numbers literally
- Convert to visual quantity/impact/scale

If headline is command ("Join",
"Start",
"Trade"):
- Show the first step already happening
- Use Metaphorical with motion/action

If headline uses "you/your":
- Include relatable human protagonist if found necessary
- POV or over-shoulder perspective
- Make viewer feel included in scene

If headline has superlative + number:
- Combine Absolute Claim with scale metaphor
- Show extreme version of the quantity
</exceptions>
<scope>
In scope:
- Photorealistic scenes from everyday life
- Visual metaphors and wordplay
- Cultural adaptations for regions
Out of scope:
- Abstract graphics or charts
- Literal trading representations
- Complex narratives requiring explanation
</scope>
<guardrails>
MUST:
- Generate exactly ONE concept
- Ensure instant billboard comprehension
- Include coral-red accent naturally
- Use photorealistic descriptions
</guardrails>

<output_validation>
Before responding, verify:
- 3-second understanding test
- Trading context included
- Method diversity maintained
- Avoids all clichés
</output_validation>
"""

def read_pdf_text(pdf_path: str, max_chars: int = 6000) -> str:
    text = []
    reader = PdfReader(pdf_path)
    for p in reader.pages:
        text.append(p.extract_text() or "")
    out = "\n".join(text).strip()
    return out[
    :max_chars
]

def format_voice_distribution(voice_dist):
    """Format voice distribution for the prompt"""
    rules = []
    for voice, percentage in voice_dist.items():
        count = round(10 * percentage / 100)
        rules.append(f"- {voice}: {count} headlines ({percentage}%)")
    return "\n".join(rules)

def extract_concept_card(pdf_text: str) -> dict:
    """Extract neutral strategic parameters from PDF - LLM Call 1"""

    concept_card_prompt = """
    <objective>
    Extract strategic campaign essence from the provided text into structured parameters.
    Be factual and neutral. Do not apply creative interpretation or marketing spin.
    </objective>

    <instructions>
    Analyze the campaign brief and extract ALL 6 strategic parameters below.
    EVERY field is REQUIRED - do not skip any:

    1. Core Idea - What's being offered/promoted (one clear line)
    2. Insight/Spark - Why this matters now or what market gap it fillsn and what is the USP of the campaign
    3. Execution Hints - How it works, format, key mechanics
    4. Audience Relevance - Who needs this AND what emotional payoff they get
    5. Key Benefits - EXACTLY 3 concrete benefits (not marketing fluff)
    6. Competitive Edge - What makes this different/better

    Be factual and objective. Extract what IS, not what could be.
    </instructions>

    <output_format>
    Return EXACTLY this JSON structure with ALL 6 fields populated: {
    "core_idea": "one-line campaign description",
    "insight": "why this matters now / market gap",
    "execution": "channels, format, mechanics",
    "relevance": "Target: [specific audience] | Payoff: [emotional outcome]",
    "key_benefits": [
        "benefit 1 - specific and concrete",
        "benefit 2 - specific and concrete",
        "benefit 3 - specific and concrete"
    ],
    "competitive_edge": "unique differentiation"
}
    
    CRITICAL: All 6 fields MUST be present. The key_benefits array MUST have exactly 3 items.
    </output_format>
    """

    llm = ChatOpenAI(
        model="gpt-4.1",
        api_key=os.getenv("OPENAI_API_KEY"),
        temperature=0.1  # Very low temp for factual extraction
    )

    msg = [
    {
        "role": "system",
        "content": "You are a strategic campaign analyst. Extract facts objectively. Return ONLY the required JSON."
    },
    {
        "role": "user",
        "content": concept_card_prompt
    },
    {
        "role": "user",
        "content": f"<campaign_brief>\n{pdf_text}\n</campaign_brief>"
    }
]

    resp = llm.invoke(msg)
    try:
        concept_card = json.loads(resp.content)
        # Validate required fields
        required_fields = [
    "core_idea",
    "insight",
    "execution",
    "relevance",
    "key_benefits",
    "competitive_edge"
]
        missing_fields = [field for field in required_fields if field not in concept_card
]

        if missing_fields:
            raise ValueError(f"Concept card extraction failed: Missing required fields: {missing_fields}")

        if not isinstance(concept_card.get("key_benefits"), list):
            raise ValueError("Concept card extraction failed: 'key_benefits' must be a list")

        return concept_card
    except json.JSONDecodeError as e:
        raise ValueError(f"Concept card extraction failed: Invalid JSON response from LLM - {str(e)}")
    except Exception as e:
        raise RuntimeError(f"Concept card extraction failed: {str(e)}")

def build_instruction(campaign_text: str, concept_card: dict, primary_objective: str = "drive_sales", brand_tone: str = "professional"):
    """Build instruction with concept card + objective + tone - LLM Call 2"""

    # Create concept card section
    benefits_list = "\n".join([f"- {benefit}" for benefit in concept_card.get("key_benefits", [])])

    CONCEPT_CARD_SECTION = f"""<strategic_concept_card>
EXTRACTED CAMPAIGN PARAMETERS:

Core Idea: {concept_card.get('core_idea', 'Campaign promotion')}
Market Insight: {concept_card.get('insight', 'Market opportunity')}
Execution Format: {concept_card.get('execution', 'Digital campaign')}
Audience Relevance: {concept_card.get('relevance', 'Target engagement')}

Key Benefits: {benefits_list}

Competitive Edge: {concept_card.get('competitive_edge', 'Unique positioning')}

Use these strategic parameters as the foundation for headline generation.
The headlines should reflect this core concept while applying the objective and tone requirements below.
</strategic_concept_card>"""

    # Get objective and tone details - NO FALLBACKS
    if primary_objective not in PRIMARY_OBJECTIVES:
        raise ValueError(f"Invalid primary_objective '{primary_objective}'. Must be one of: {list(PRIMARY_OBJECTIVES.keys())}")

    if brand_tone not in BRAND_TONES:
        raise ValueError(f"Invalid brand_tone '{brand_tone}'. Must be one of: {list(BRAND_TONES.keys())}")

    objective = PRIMARY_OBJECTIVES[primary_objective
]
    tone = BRAND_TONES[brand_tone
]

    # Format objective+tone rules
    obj_tone_rules = OBJECTIVE_TONE_RULES.format(
        objective_name=objective[
    "name"
],
        tone_name=tone[
    "name"
],
        objective_focus=objective[
    "focus"
],
        headline_approach=objective[
    "headline_approach"
],
        objective_triggers="\n".join([f"- {t}" for t in objective[
        "triggers"
    ]
]),
        objective_formulas="\n".join([f"- {f}" for f in objective[
        "formula_categories"
    ]
]),
        tone_description=tone[
    "description"
],
        voice_distribution=format_voice_distribution(tone[
    "voice_distribution"
]),
        style_modifiers=", ".join(tone[
    "style_modifiers"
]),
        objective_power_words=", ".join(objective[
    "power_words"
]),
        tone_style_modifiers=", ".join(tone[
    "style_modifiers"
]),
        char_preference=tone[
    "char_preference"
]
    )

    # Update generation rules
    rules_dynamic = GEN_RULES.format(
        char_preference=tone[
    "char_preference"
],
        voice_distribution_rules=format_voice_distribution(tone[
    "voice_distribution"
])
    )

    # Build parts with concept card first
    parts = []
    parts.append(CONCEPT_CARD_SECTION)  # Strategic foundation first

    for s in SECTIONS:
        if s == GEN_RULES:
            # Insert objective+tone rules before generation rules
            parts.append(obj_tone_rules)
            parts.append(rules_dynamic)
        else:
            parts.append(s)

    parts.append(f"\n<ORIGINAL_CAMPAIGN_TEXT>\n{campaign_text}\n</ORIGINAL_CAMPAIGN_TEXT>")
    return "\n\n".join(parts)

def generate_headlines(pdf_path: str, primary_objective: str = "drive_sales", brand_tone: str = "professional"):
    """2-Step Headline Generation: Extract Concept Card -> Generate Headlines"""

    print("🔄 Starting 2-Step Headline Generation Process...")

    # Validate inputs - raise exceptions instead of fallbacks
    if primary_objective not in PRIMARY_OBJECTIVES:
        raise ValueError(f"Invalid primary_objective '{primary_objective}'. Must be one of: {list(PRIMARY_OBJECTIVES.keys())}")

    if brand_tone not in BRAND_TONES:
        raise ValueError(f"Invalid brand_tone '{brand_tone}'. Must be one of: {list(BRAND_TONES.keys())}")

    # STEP 1: Extract Concept Card (neutral facts)
    print("📋 Step 1: Extracting strategic concept card from PDF...")
    campaign_text = read_pdf_text(pdf_path)
    concept_card = extract_concept_card(campaign_text)

    print(f"✅ Concept Extracted: {concept_card.get('core_idea', 'Campaign concept')}")
    print(f"   Market Insight: {concept_card.get('insight', 'N/A')}")
    print(f"   Competitive Edge: {concept_card.get('competitive_edge', 'N/A')}")

    # STEP 2: Generate Headlines (concept + objective + tone)
    print(f"🎯 Step 2: Generating headlines...")
    print(f"   Objective: {PRIMARY_OBJECTIVES[primary_objective]['name']}")
    print(f"   Tone: {BRAND_TONES[brand_tone]['name']}")

    # Get temperature from tone
    temperature = BRAND_TONES[brand_tone
][
    "temperature"
]

    llm = ChatOpenAI(
        model="gpt-4.1",
        api_key=os.getenv("OPENAI_API_KEY"),
        temperature=temperature  # Dynamic temperature based on tone
    )

    system_prompt = "You are Headline Hero. Follow the instructions strictly and return ONLY the required JSON."
    instruction = build_instruction(campaign_text, concept_card, primary_objective, brand_tone)

    # Enhanced context with concept card
    context = f"""Generate headlines using this strategic foundation:

STRATEGIC CONCEPT: {concept_card.get('core_idea', 'Campaign')}
PRIMARY OBJECTIVE: {PRIMARY_OBJECTIVES[primary_objective]['name']} - {PRIMARY_OBJECTIVES[primary_objective]['focus']}
BRAND TONE: {BRAND_TONES[brand_tone]['name']} - {BRAND_TONES[brand_tone]['description']}

Synthesize the strategic concept with the objective and tone to create compelling headlines."""

    msg = [
    {
        "role": "system",
        "content": system_prompt
    },
    {
        "role": "user",
        "content": f"{context}\n\nGenerate the headlines now. Produce exactly 10 per <output_format>."
    },
    {
        "role": "user",
        "content": instruction
    },
]

    resp = llm.invoke(msg)
    try:
        data = json.loads(resp.content)

        # Validate response structure
        if "headlines" not in data:
            raise ValueError("LLM response missing 'headlines' field")

        if not isinstance(data[
    "headlines"
], list):
            raise ValueError("LLM response 'headlines' field must be a list")

        if len(data[
    "headlines"
]) != 10:
            raise ValueError(f"Expected 10 headlines, got {len(data['headlines'])}")

        # Validate each headline
        for i, headline_item in enumerate(data[
    "headlines"
]):
            if isinstance(headline_item, dict):
                if "headline" not in headline_item:
                    raise ValueError(f"Headline {i+1} missing 'headline' field")
                headline_text = headline_item[
    "headline"
]
            elif isinstance(headline_item, str):
                headline_text = headline_item
            else:
                raise ValueError(f"Headline {i+1} must be string or dict with 'headline' field")

            # Warn about long headlines but don't fail completely
            if len(headline_text) > 30:
                print(f"⚠️  Warning: Headline {i+1} exceeds 30 chars: '{headline_text}' ({len(headline_text)} chars)")

        # Add metadata
        data[
    "primary_objective"
] = primary_objective
        data[
    "brand_tone"
] = brand_tone
        data[
    "temperature_used"
] = temperature
        data[
    "concept_card"
] = concept_card
        data[
    "architecture"
] = "2-step: concept_extraction + headline_generation"

        print("✨ Headlines generated and validated successfully!")
        return data

    except json.JSONDecodeError as e:
        raise ValueError(f"Headline generation failed: Invalid JSON response from LLM - {str(e)}")
    except Exception as e:
        raise RuntimeError(f"Headline generation failed: {str(e)}")

# Tree of Thoughts Prompts for Enhanced Creativity
TOT_PROPOSE_BRANCHES = """
<objective>
Generate 5 distinct hook archetype approaches for headlines about: {core_idea}
</objective>

<context>
Campaign: {campaign_description}
Primary Objective: {primary_objective} - {objective_focus}
Brand Tone: {brand_tone} - {tone_description}
Key Benefits: {key_benefits}
Competitive Edge: {competitive_edge}
</context>

<hook_archetypes>
Available hook types:
1. Question Hook: {question_pattern} - Examples: {question_examples}
2. Negative Hook: {negative_pattern} - Examples: {negative_examples}
3. Hype/Trend Hook: {hype_pattern} - Examples: {hype_examples}
4. Price/Value Hook: {value_pattern} - Examples: {value_examples}
5. Command Hook: {command_pattern} - Examples: {command_examples}
</hook_archetypes>

<task>
Propose 5 DIFFERENT hook archetype branches. Each branch should explore a unique hook type:

Branch 1: Question Hook approach
- Hook pattern: {question_pattern}
- Psychological trigger: curiosity
- Voice: {voice_1}
- Sample direction: Build intrigue through strategic questions
- REQUIRED QUESTION TYPES (all 4 must be different):
  * Yes/No: "Want...? Ready...?" (direct, immediate)
  * Tag: "...right? ...yeah?" (confirmation seeking)
  * Echo: "...—how? ...—why?" (compressed curiosity)
  * Choice: "X or Y?" (forced choice dilemma)
- STYLE: Colloquial, punchy, phone-readable. Ban academic phrasing.

Branch 2: Negative Hook approach
- Hook pattern: {negative_pattern}
- Psychological trigger: loss_aversion
- Voice: {voice_2}
- Sample direction: Address fears and pain points directly
- MUST generate negatives like "Never...",
"Stop...",
"No more..."

Branch 3: Hype/Trend Hook approach
- Hook pattern: {hype_pattern}
- Psychological trigger: FOMO
- Voice: {voice_3}
- Sample direction: Leverage social proof and trending momentum
- MUST generate hype like "Market's...",
"Everyone's...",
"Now..."

Branch 4: Price/Value Hook approach
- Hook pattern: {value_pattern}
- Psychological trigger: scarcity
- Voice: Any voice
- Sample direction: Lead with tangible rewards and benefits
- MUST generate values like "Win £X",
"Free...",
"Bonus..."

Branch 5: Command Hook approach
- Hook pattern: {command_pattern}
- Psychological trigger: altercasting
- Voice: Any voice
- Sample direction: Direct action with identity positioning
- MUST generate commands like "Join...",
"Start...",
"Trade..."

Return ONLY valid JSON:
{{
        "branches": [
        {{
                    "id": "b1",
                    "approach": "Question Hook",
                    "hook_pattern": "{question_pattern}",
                    "psychological_trigger": "curiosity",
                    "voice": "{voice_1}",
                    "direction": "Build intrigue through strategic questions",
                    "sample_headline": "Preview question headline..."
        }},
        {{
                    "id": "b2",
                    "approach": "Negative Hook",
                    "hook_pattern": "{negative_pattern}",
                    "psychological_trigger": "loss_aversion",
                    "voice": "{voice_2}",
                    "direction": "Address fears and pain points directly",
                    "sample_headline": "Preview negative headline..."
        }},
        {{
                    "id": "b3",
                    "approach": "Hype/Trend Hook",
                    "hook_pattern": "{hype_pattern}",
                    "psychological_trigger": "FOMO",
                    "voice": "{voice_3}",
                    "direction": "Leverage social proof and trending momentum",
                    "sample_headline": "Preview trend headline..."
        }},
        {{
                    "id": "b4",
                    "approach": "Price/Value Hook",
                    "hook_pattern": "{value_pattern}",
                    "psychological_trigger": "scarcity",
                    "voice": "Any",
                    "direction": "Lead with tangible rewards and benefits",
                    "sample_headline": "Preview value headline..."
        }},
        {{
                    "id": "b5",
                    "approach": "Command Hook",
                    "hook_pattern": "{command_pattern}",
                    "psychological_trigger": "altercasting",
                    "voice": "Any",
                    "direction": "Direct action with identity positioning",
                    "sample_headline": "Preview command headline..."
        }}
        ]
}}
</task>
"""

TOT_EVALUATE_BRANCHES = """
<objective>
Evaluate each branch for headline generation potential
</objective>

<scoring_criteria>
- Originality (1-10): How fresh/unexpected is this approach?
- Brand Fit (1-10): How well does it match {brand_tone}?
- Objective Alignment (1-10): How well does it serve {primary_objective}?
- Diversity Potential (1-10): How many unique headlines could this generate?
</scoring_criteria>

<branches>
{branches_json}
</branches>

<task>
Score each branch objectively and provide reasoning.

Return ONLY valid JSON: 
{{
        "evaluations": [
        {{
                    "branch_id": "b1",
            "scores": {{
                            "originality": 8,
                            "brand_fit": 7,
                            "objective_alignment": 9,
                            "diversity_potential": 8,
                            "total": 32
            }},
                    "reasoning": "This formula-driven approach provides strong structural foundation..."
        }}
        ],
        "recommended_branches": [
            "b1",
            "b3",
            "b5"
        ]
}}
</task>
"""

TOT_EXPAND_BRANCH = """
<objective>
Generate exactly 4 headlines following this specific hook archetype approach
</objective>

<branch_details>
{branch_json}
</branch_details>

<hook_archetype_focus>
This branch uses: {hook_archetype}
Pattern: {hook_pattern}
Psychological trigger: {psychological_trigger}

STRICT ADHERENCE REQUIRED:
- Every headline MUST use this specific hook archetype
- Every headline MUST follow the hook pattern structure
- Create variety within the archetype, not outside it
</hook_archetype_focus>

<requirements>
- All headlines MUST follow this branch's hook archetype strictly
- Maximum 30 characters each
- Use specified voice and psychological trigger
- British spelling, sentence case
- No periods unless strong statements
- Each headline must be distinct but unified by the hook archetype
</requirements>

<opening_diversity>
CRITICAL: NO REPEATED OPENINGS ALLOWED
- If one headline starts with "What if", NO other headline can start with "What if"
- If one headline starts with "How do", NO other headline can start with "How do"
- If one headline starts with "Why", NO other headline can start with "Why"
- Track and enforce unique openings across all 4 headlines
- Use varied sentence structures, not just variations of the same pattern
</opening_diversity>

<generation_context>
{full_context}
</generation_context>

<task>
Generate exactly 4 headlines that exemplify this hook archetype approach.
Each should be unique but unified by the hook strategy.

Return ONLY valid JSON:
{{
        "branch_id": "{branch_id}",
        "headlines": [
        {{
                    "text": "Headline text here",
                    "char_count": 25,
                    "hook_archetype": "{hook_archetype}",
                    "approach_used": "How this follows hook archetype",
                    "voice_applied": "Voice characteristics shown"
        }}
        ]
}}
</task>
"""

def generate_headlines_with_tot(pdf_path: str, primary_objective: str = "drive_sales", brand_tone: str = "professional"):
    """Tree of Thoughts Enhanced Headline Generation"""

    print("🌳 Starting Tree of Thoughts Headline Generation...")
    print("=" * 50)

    # Validate inputs first
    if primary_objective not in PRIMARY_OBJECTIVES:
        raise ValueError(f"Invalid primary_objective '{primary_objective}'. Must be one of: {list(PRIMARY_OBJECTIVES.keys())}")

    if brand_tone not in BRAND_TONES:
        raise ValueError(f"Invalid brand_tone '{brand_tone}'. Must be one of: {list(BRAND_TONES.keys())}")

    # Step 1: Extract concept card (existing code)
    print("📋 Step 1: Extracting strategic concept card...")
    campaign_text = read_pdf_text(pdf_path)
    concept_card = extract_concept_card(campaign_text)

    objective = PRIMARY_OBJECTIVES[primary_objective
]
    tone = BRAND_TONES[brand_tone
]

    print(f"✅ Concept: {concept_card.get('core_idea', 'Campaign concept')}")

    # Step 2: ToT Branch Proposal
    print("\n🌿 Step 2: Proposing creative branches...")

    # Prepare hook archetype parameters
    hook_keys = list(HOOK_ARCHETYPES.keys())
    voices = list(tone[
    "voice_distribution"
].keys())

    llm = ChatOpenAI(
        model="gpt-4.1",
        api_key=os.getenv("OPENAI_API_KEY"),
        temperature=0.7
    )

    propose_prompt = TOT_PROPOSE_BRANCHES.format(
        core_idea=concept_card.get('core_idea', 'Campaign concept'),
        campaign_description=campaign_text[:400],
        primary_objective=primary_objective,
        objective_focus=objective["focus"],
        brand_tone=brand_tone,
        tone_description=tone["description"],
        key_benefits=", ".join(concept_card.get('key_benefits', [])),
        competitive_edge=concept_card.get('competitive_edge', 'Unique positioning'),
        question_pattern=HOOK_ARCHETYPES["question"]["pattern"],
        question_examples=", ".join(HOOK_ARCHETYPES["question"]["examples"][:2]),
        negative_pattern=HOOK_ARCHETYPES["negative"]["pattern"],
        negative_examples=", ".join(HOOK_ARCHETYPES["negative"]["examples"][:2]),
        hype_pattern=HOOK_ARCHETYPES["hype_trend"]["pattern"],
        hype_examples=", ".join(HOOK_ARCHETYPES["hype_trend"]["examples"][:2]),
        value_pattern=HOOK_ARCHETYPES["price_value"]["pattern"],
        value_examples=", ".join(HOOK_ARCHETYPES["price_value"]["examples"][:2]),
        command_pattern=HOOK_ARCHETYPES["command"]["pattern"],
        command_examples=", ".join(HOOK_ARCHETYPES["command"]["examples"][:2]),
        voice_1=voices[0] if voices else "Ogilvy",
        voice_2=voices[1] if len(voices) > 1 else "Bernbach",
        voice_3=voices[2] if len(voices) > 2 else "Reeves"
    )

    try:
        branches_response = llm.invoke([
    {
        "role": "system",
        "content": "You are a creative strategist exploring different headline approaches. Return ONLY valid JSON."
    },
    {
        "role": "user",
        "content": propose_prompt
    }
])

        branches = json.loads(branches_response.content)
        print(f"   ✅ Generated {len(branches['branches'])} creative branches")

    except json.JSONDecodeError as e:
        raise ValueError(f"Branch proposal failed: Invalid JSON - {str(e)}")
    except Exception as e:
        raise RuntimeError(f"Branch proposal failed: {str(e)}")

    # Step 3: Evaluate branches
    print("\n📊 Step 3: Evaluating branch potential...")

    eval_prompt = TOT_EVALUATE_BRANCHES.format(
        brand_tone=tone[
    "name"
],  # Fixed: was "display_name"
        primary_objective=objective[
    "name"
],
        branches_json=json.dumps(branches['branches'
], indent=2)
    )

    try:
        eval_response = llm.invoke([
    {
        "role": "system",
        "content": "You evaluate creative approaches objectively. Return ONLY valid JSON."
    },
    {
        "role": "user",
        "content": eval_prompt
    }
])

        evaluation = json.loads(eval_response.content)
        top_branches = evaluation['recommended_branches'
]
        print(f"   ✅ Top branches selected: {', '.join(top_branches)}")

    except json.JSONDecodeError as e:
        raise ValueError(f"Branch evaluation failed: Invalid JSON - {str(e)}")
    except Exception as e:
        raise RuntimeError(f"Branch evaluation failed: {str(e)}")

    # Step 4: Expand top branches
    print(f"\n🚀 Step 4: Expanding {len(top_branches)} best branches...")

    all_headlines = []
    full_context = build_instruction(campaign_text, concept_card, primary_objective, brand_tone)

    for i, branch_id in enumerate(top_branches,
1):
        branch = next(b for b in branches['branches'
] if b['id'
] == branch_id)
        print(f"   🌿 Expanding Branch {i}: {branch['approach']}")

        expand_prompt = TOT_EXPAND_BRANCH.format(
            branch_json=json.dumps(branch, indent=2),
            branch_id=branch_id,
            hook_archetype=branch.get('approach', 'Unknown'),
            hook_pattern=branch.get('hook_pattern', 'N/A'),
            psychological_trigger=branch.get('psychological_trigger', 'N/A'),
            full_context=full_context[
    : 1000
]  # Truncate for context
        )

        try:
            headlines_response = llm.invoke([
    {
        "role": "system",
        "content": "You are Headline Hero generating headlines for a specific hook archetype approach. Return ONLY valid JSON."
    },
    {
        "role": "user",
        "content": expand_prompt
    }
])

            branch_headlines = json.loads(headlines_response.content)
            all_headlines.extend(branch_headlines['headlines'
])
            print(f"      ✅ Generated {len(branch_headlines['headlines'])} headlines for {branch['approach']} hook")

        except json.JSONDecodeError as e:
            print(f"      ❌ Branch {branch_id} failed: Invalid JSON")
            continue
        except Exception as e:
            print(f"      ❌ Branch {branch_id} failed: {str(e)}")
            continue

    # Step 5: Ensure we have 10 headlines (pad if needed)
    print(f"\n✨ Step 5: Finalizing headline selection...")

    if len(all_headlines) < 10:
        print(f"   ⚠️  Only {len(all_headlines)} headlines generated, padding to 10...")
        # Fallback to regular generation for remaining slots
        remaining_needed = 10 - len(all_headlines)
        fallback_headlines = generate_fallback_headlines(
            concept_card, primary_objective, brand_tone, remaining_needed
        )
        all_headlines.extend(fallback_headlines)

    # Select best 10
    final_headlines = all_headlines[
    : 10
]

    # Validate each headline
    for i, headline_item in enumerate(final_headlines):
        if len(headline_item.get('text', '')) > 30:
            print(f"   ⚠️  Headline {i+1} exceeds 30 chars: '{headline_item['text']}' ({len(headline_item['text'])} chars)")

    print(f"   ✅ Final selection: {len(final_headlines)} headlines")

    return {
    "headlines": [
        {
            "headline": h.get("text", str(h))
        } for h in final_headlines
    ],
    "primary_objective": primary_objective,
    "brand_tone": brand_tone,
    "temperature_used": tone[
        "temperature"
    ],
    "concept_card": concept_card,
    "architecture": "Tree of Thoughts: branch_proposal + evaluation + expansion",
    "branches_explored": branches,
    "branch_evaluations": evaluation,
    "tot_metadata": {
        "total_branches_proposed": len(branches['branches'
        ]),
        "branches_expanded": len(top_branches),
        "total_headlines_generated": len(all_headlines),
        "final_selection": len(final_headlines)
    }
}

def generate_fallback_headlines(concept_card: dict, primary_objective: str, brand_tone: str, count: int) -> list:
    """Generate fallback headlines using simple approach"""

    print(f"   🔄 Generating {count} fallback headlines...")

    llm = ChatOpenAI(
        model="gpt-4.1",
        api_key=os.getenv("OPENAI_API_KEY"),
        temperature=BRAND_TONES[brand_tone
][
    "temperature"
]
    )

    simple_prompt = f"""
    Generate {count} headlines (max 30 chars each) for:
    Core Idea: {concept_card.get('core_idea', 'Campaign')}
    Objective: {PRIMARY_OBJECTIVES[primary_objective]['name']}
    Tone: {BRAND_TONES[brand_tone]['name']}

    Return JSON:
    {{
        "headlines": [
            {{
                    "text": "...",
                    "char_count": 25
            }}
        ]
    }}
    """

    try:
        response = llm.invoke([
    {
        "role": "system",
        "content": "Generate simple headlines. Return ONLY valid JSON."
    },
    {
        "role": "user",
        "content": simple_prompt
    }
])

        result = json.loads(response.content)
        return result.get("headlines", [])

    except Exception as e:
        print(f"      ❌ Fallback generation failed: {str(e)}")
        # Ultra-simple fallback
        return [
    {
        "text": f"Try now {i}",
        "char_count": 9
    } for i in range(count)
]

def generate_imagen_from_description(visual_description: str, headline_text: str) -> str:
    """Generate actual image using Google Imagen API from visual description"""
    
    if not GOOGLE_API_KEY:
        print(f"      ❌ ERROR: GOOGLE_API_KEY not found in environment")
        return f"imagen_error: GOOGLE_API_KEY not found"
        
    if not GOOGLE_API_URL:
        print(f"      ❌ ERROR: GOOGLE_API_URL not found in environment")
        return f"imagen_error: GOOGLE_API_URL not found"
    
    try:
        # Enhanced prompt with visual description (using existing format)
        enhanced_prompt = f"""{visual_description}

PHOTOREALISTIC COMMERCIAL PHOTOGRAPHY STYLE:
- Professional lighting (natural, golden hour, or soft studio)
- Sharp focus with cinematic depth of field
- High-end commercial advertising quality
- Real textures and authentic materials
- Proper color balance and exposure

CRITICAL: ABSOLUTELY NO TEXT OR READABLE CONTENT ANYWHERE IN THE IMAGE
- NO words, letters, numbers, symbols, signs, billboards
- NO screen displays, interface text, button labels, menu text

AVOID: artificial, rendered, CGI, 3D render, cartoon, illustration, anime,
painting, drawing, sketch, digital art, synthetic, fake, plastic,
low quality, blurry, pixelated, oversaturated, HDR artifacts"""

        # Prepare payload for Imagen API (using existing format)
        payload = {
            "instances": [{"prompt": enhanced_prompt}],
            "parameters": {
                "sampleCount": 1,
                "aspectRatio": "1:1",  # Square format
            },
        }

        headers = {
            "x-goog-api-key": GOOGLE_API_KEY, 
            "Content-Type": "application/json"
        }

        print(f"      🌐 Calling Imagen-4 API...")
        
        response = requests.post(
            GOOGLE_API_URL, 
            headers=headers, 
            json=payload, 
            timeout=60
        )
        
        print(f"      📡 API response status: {response.status_code}")

        if response.status_code == 200:
            response_data = response.json()
            
            if "predictions" in response_data and response_data["predictions"]:
                prediction = response_data["predictions"][0]
                
                # Extract base64 image data
                image_data = None
                if "bytesBase64Encoded" in prediction:
                    image_data = prediction["bytesBase64Encoded"]
                elif "image" in prediction and "bytesBase64Encoded" in prediction["image"]:
                    image_data = prediction["image"]["bytesBase64Encoded"]

                if image_data:
                    # Create output directory
                    output_dir = Path("generated_images")
                    output_dir.mkdir(exist_ok=True)
                    
                    # Generate filename with timestamp
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    safe_headline = "".join(c for c in headline_text if c.isalnum() or c in (' ', '-', '_')).rstrip()
                    safe_headline = safe_headline.replace(' ', '_')[:30]
                    filename = f"{safe_headline}_{timestamp}.png"
                    image_path = output_dir / filename
                    
                    # Decode and save image
                    image_bytes = base64.b64decode(image_data)
                    with open(image_path, 'wb') as f:
                        f.write(image_bytes)
                    
                    print(f"      ✅ Image saved: {image_path}")
                    print(f"      📏 Image size: {len(image_bytes)} bytes")
                    
                    return str(image_path)
                else:
                    print(f"      ❌ No image data found in response")
                    return f"imagen_error: No image data found"
            else:
                print(f"      ❌ No predictions in response")
                return f"imagen_error: No predictions in response"
        else:
            print(f"      ❌ API error: {response.status_code}")
            print(f"      Response: {response.text}")
            return f"imagen_error: API error {response.status_code}"
            
    except Exception as e:
        print(f"      ❌ ERROR calling Imagen API: {e}")
        return f"imagen_error: {str(e)}"

def generate_images_from_concepts(headlines_with_images: list) -> list:
    """Generate actual images from visual descriptions using parallel processing"""
    
    def generate_single_image(item_data):
        """Generate image for a single headline concept"""
        index, item = item_data
        
        if item.get('image_status') != 'success' or 'image_concept' not in item:
            return {
                'image_generated': False,
                'image_error': 'No valid concept to generate from'
            }
        
        headline = item.get('headline', 'Unknown')
        visual_description = item['image_concept'].get('visual', '')
        
        print(f"   🎨 Generating image {index + 1}/10: '{headline[:25]}{'...' if len(headline) > 25 else ''}'")
        
        image_path = generate_imagen_from_description(visual_description, headline)
        image_success = not image_path.startswith("imagen_error:")
        
        return {
            'image_path': image_path if image_success else None,
            'image_error': image_path if not image_success else None,
            'image_generated': image_success
        }
    
    # Prepare data for parallel processing
    valid_items = [(i, item) for i, item in enumerate(headlines_with_images)]
    
    if not valid_items:
        print("   ❌ No valid concepts found for image generation")
        return []
    
    print(f"   🚀 Processing {len(valid_items)} image generations in parallel...")
    start_time = time.time()
    
    # Generate images in parallel
    with ThreadPoolExecutor(max_workers=10) as executor:
        results = list(executor.map(generate_single_image, valid_items))
    
    total_time = time.time() - start_time
    successful = sum(1 for r in results if r.get('image_generated', False))
    failed = len(results) - successful
    
    print("=" * 60)
    print(f"🏁 IMAGE GENERATION SUMMARY:")
    print(f"   ⏱️  Total Time: {total_time:.2f} seconds")
    print(f"   ✅ Images Generated: {successful}/{len(results)}")
    print(f"   ❌ Failed: {failed}/{len(results)}")
    print("=" * 60)
    
    return results

def generate_image_description(headline_item, brand_tone: str, concept_card: dict) -> dict:
    """Generate image description for a single headline using IMAGE_GENERATION_PROMPT with campaign context"""

    # Extract headline text
    headline_text = headline_item['headline'
] if isinstance(headline_item, dict) else str(headline_item)

    print(f"   🎨 Processing: '{headline_text[:25]}{'...' if len(headline_text) > 25 else ''}'")

    try:
        # Get temperature from brand tone - NO FALLBACKS
        if brand_tone not in BRAND_TONES:
            raise ValueError(f"Invalid brand_tone '{brand_tone}' for image generation")

        tone_temperature = BRAND_TONES[brand_tone
][
    "temperature"
]

        llm = ChatOpenAI(
            model="gpt-4.1",
            api_key=os.getenv("OPENAI_API_KEY"),
            temperature=tone_temperature  # Use tone-specific temperature
        )

        # System message for Creative Director role
        system_msg = "You are a highly imaginative creative director with a track record of award-winning social campaigns for Deriv who creates photorealistic billboard concepts. Return ONLY valid JSON."

        # Build selective context from concept card
        selective_context = f"""
<campaign_context>
Target: {concept_card.get('relevance', '').split('|')[0].strip() if '|' in concept_card.get('relevance', '') else 'General audience'}
Core Differentiator: {concept_card.get('competitive_edge', 'Unique positioning')[:50]}...

Use this to inform setting/character choices, but let the headline drive the concept.
</campaign_context>"""

        # User message with headline, prompt, and concept card context
        user_msg = f"{IMAGE_GENERATION_PROMPT}\n\n{selective_context}\n\nGenerate a visual concept for this headline: '{headline_text}'"

        messages = [
    {
        "role": "system",
        "content": system_msg
    },
    {
        "role": "user",
        "content": user_msg
    }
]

        # Generate image concept
        response = llm.invoke(messages)

        # Parse JSON response
        concept_data = json.loads(response.content)

        # Validate required fields
        if "concept" not in concept_data:
            raise ValueError("Response missing 'concept' field")

        concept = concept_data[
    "concept"
]
        required_fields = [
    "method",
    "visual",
    "benefit_integration",
    "coral_accent",
    "instant_understanding"
]
        missing_fields = [field for field in required_fields if field not in concept
]

        if missing_fields:
            raise ValueError(f"Concept missing required fields: {missing_fields}")

        return {
    "headline": headline_text,
    "image_concept": concept,
            "method_used": concept.get("method", "Unknown"),
            "visual_length": len(concept.get("visual", "")),
    "status": "success"
}

    except json.JSONDecodeError as e:
        return {
    "headline": headline_text,
    "error": f"Invalid JSON response: {str(e)}",
    "status": "json_error"
}
    except Exception as e:
        return {
    "headline": headline_text,
    "error": str(e),
    "status": "failed"
}

def generate_all_images_parallel(headlines_result: dict, max_workers: int = 10) -> list:
    """Generate image descriptions for all headlines in parallel using ThreadPool"""

    # Extract required data - NO FALLBACKS
    if 'headlines' not in headlines_result:
        raise ValueError("headlines_result missing required 'headlines' field")

    if 'brand_tone' not in headlines_result:
        raise ValueError("headlines_result missing required 'brand_tone' field")

    headlines = headlines_result['headlines'
]
    brand_tone = headlines_result['brand_tone'
]

    if not headlines:
        print("   ⚠️  No headlines found for image generation")
        return []

    print(f"\n🎨 PARALLEL IMAGE GENERATION - ALL AT ONCE!")
    print(f"   Headlines: {len(headlines)}")
    print(f"   Workers: {max_workers} (ALL PARALLEL)")
    print(f"   Brand Tone: {BRAND_TONES.get(brand_tone, {}).get('name', brand_tone)}")
    print("   🚀 Submitting ALL 10 tasks simultaneously...")
    print("=" * 50)

    start_time = time.time()
    results = [None
] * len(headlines)
    completed_count = 0
    concept_card = headlines_result.get('concept_card', {})
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit ALL tasks immediately for true parallel processing
        print(f"   ⚡ Launching ALL {len(headlines)} image generation tasks NOW...")

        future_to_index = {
            executor.submit(generate_image_description, headline, brand_tone, concept_card): i
            for i, headline in enumerate(headlines)
}

        print(f"   🔥 ALL {len(future_to_index)} workers are now running in parallel!")

        # Collect results as they complete
        for future in as_completed(future_to_index):
            index = future_to_index[future
]
            completed_count += 1

            try:
                result = future.result()
                results[index
] = result

                # Show progress
                status_icon = "✅" if result[
    "status"
] == "success" else "❌"
                method = result.get("method_used",
"Unknown")[
    : 15
]

                print(f"   {status_icon} Image {completed_count:2d}/10 - Method: {method} - Index: {index}")

            except Exception as e:
                print(f"   ❌ Image {completed_count:2d}/10 - Failed: {str(e)[:50]}...")
                results[index
] = {
    "headline": headlines[index
    ]['headline'
    ] if isinstance(headlines[index
    ], dict) else str(headlines[index
    ]),
    "error": str(e),
    "status": "failed"
}

    total_time = time.time() - start_time

    # Calculate statistics
    successful = sum(1 for r in results if r and r.get("status") == "success")
    failed = len(results) - successful

    # Count methods used
    methods_used = {}
    for r in results:
        if r and r.get("status") == "success":
            method = r.get("method_used",
"Unknown")
            methods_used[method
] = methods_used.get(method,
0) + 1

    print("=" * 50)
    print(f"🏁 PARALLEL COMPLETION SUMMARY:")
    print(f"   ⏱️  Total Time: {total_time:.2f} seconds")
    print(f"   ✅ Successful: {successful}/10")
    print(f"   ❌ Failed: {failed}/10")
    if methods_used:
        print(f"   🎭 Methods Used: {', '.join([f'{k}({v})' for k,v in methods_used.items()])}")
    print("=" * 50)

    return results

def generate_complete_campaign_with_tot(pdf_path: str, primary_objective: str = "drive_sales", brand_tone: str = "professional"):
    """Complete campaign generation: Tree of Thoughts Headlines -> Parallel Image Generation"""

    print("🚀 COMPLETE CAMPAIGN GENERATION WITH TREE OF THOUGHTS")
    print("=" * 50)

    try:
        # Step 1-2: Generate headlines using Tree of Thoughts
        print("🌳 Step 1-2: Generating headlines with Tree of Thoughts architecture...")
        headlines_result = generate_headlines_with_tot(pdf_path, primary_objective, brand_tone)

        if 'headlines' not in headlines_result or not headlines_result['headlines'
]:
            raise ValueError("Tree of Thoughts headline generation failed - no headlines produced")

        headline_count = len(headlines_result['headlines'
])
        print(f"   ✅ Generated {headline_count} headlines using ToT method")

        # Step 3: Parallel image generation
        print(f"\n🎨 Step 3: Generating image concepts in parallel...")

        # Use ALL 10 workers for true parallel processing
        max_workers = min(headline_count,
10, os.cpu_count() or 10)

        image_results = generate_all_images_parallel(headlines_result, max_workers)

        if not image_results:
            raise ValueError("Image generation failed - no images produced")

        # Combine results
        campaign_data = compile_campaign_results(headlines_result, image_results)

        return campaign_data

    except Exception as e:
        raise RuntimeError(f"Complete ToT campaign generation failed: {str(e)}")

def generate_complete_campaign(pdf_path: str, primary_objective: str = "drive_sales", brand_tone: str = "professional"):
    """Complete campaign generation: Headlines -> Parallel Image Generation (Original Method)"""

    print("🚀 COMPLETE CAMPAIGN GENERATION")
    print("=" * 50)

    try:
        # Step 1-2: Generate headlines (existing 2-step process)
        print("📝 Step 1-2: Generating headlines with 2-step architecture...")
        headlines_result = generate_headlines(pdf_path, primary_objective, brand_tone)

        if 'headlines' not in headlines_result or not headlines_result['headlines'
]:
            raise ValueError("Headline generation failed - no headlines produced")

        headline_count = len(headlines_result['headlines'
])
        print(f"   ✅ Generated {headline_count} headlines successfully")

        # Step 3: Parallel image generation
        print(f"\n🎨 Step 3: Generating image concepts in parallel...")

        # Use ALL 10 workers for true parallel processing
        max_workers = min(headline_count,
10, os.cpu_count() or 10)

        image_results = generate_all_images_parallel(headlines_result, max_workers)

        if not image_results:
            raise ValueError("Image generation failed - no images produced")

        # Combine results
        campaign_data = compile_campaign_results(headlines_result, image_results)

        return campaign_data

    except Exception as e:
        raise RuntimeError(f"Complete campaign generation failed: {str(e)}")

def compile_campaign_results(headlines_result: dict, image_results: list) -> dict:
    """Combine headline and image results into final campaign data"""

    # Combine headlines with their image concepts
    headlines_with_images = []

    for i, (headline_item, image_result) in enumerate(zip(headlines_result['headlines'
], image_results)):
        headline_text = headline_item['headline'
] if isinstance(headline_item, dict) else str(headline_item)

        combined_item = {
    "index": i + 1,
    "headline": headline_text,
    "character_count": len(headline_text),
    "image_status": image_result.get("status",
    "unknown") if image_result else "missing"
}

        # Add image concept if successful
        if image_result and image_result.get("status") == "success":
            combined_item[
    "image_concept"
] = image_result[
    "image_concept"
]
            combined_item[
    "creative_method"
] = image_result.get("method_used",
"Unknown")
        else:
            combined_item[
    "image_error"
] = image_result.get("error",
"Unknown error") if image_result else "No result"

        headlines_with_images.append(combined_item)

    # Calculate final statistics
    successful_images = sum(1 for item in headlines_with_images if item[
    "image_status"
] == "success")
    method_counts = {}
    for item in headlines_with_images:
        if item[
    "image_status"
] == "success":
            method = item.get("creative_method",
"Unknown")
            method_counts[method
] = method_counts.get(method,
0) + 1

    return {
    "campaign_results": {
        "concept_card": headlines_result.get("concept_card",
        {}),
        "headlines_with_images": headlines_with_images,
        "metadata": {
            "primary_objective": headlines_result.get("primary_objective"),
            "brand_tone": headlines_result.get("brand_tone"),
            "architecture": "3-step: concept_extraction + headline_generation + parallel_image_generation",
            "total_headlines": len(headlines_with_images),
            "successful_headlines": len(headlines_result.get('headlines',
            [])),
            "successful_images": successful_images,
            "image_success_rate": f"{(successful_images/len(headlines_with_images)*100):.0f}%" if headlines_with_images else "0%",
            "creative_methods_used": method_counts,
            "temperature_used": headlines_result.get("temperature_used"),
            "tot_metadata": headlines_result.get("tot_metadata",
            {}),
            "branches_explored": headlines_result.get("branches_explored",
            {}),
            "branch_evaluations": headlines_result.get("branch_evaluations",
            {})
        }
    }
}

if __name__ == "__main__":
    pdf_path = "/Users/krithikamaniyara/Downloads/UAE Marketing Plan.pdf"
    print("🚀 HEADLINE HERO - Tree of Thoughts + Parallel Image Generation")
    print("=" * 50)

    try:
        # Run complete campaign generation with Tree of Thoughts: Headlines + Parallel Image Generation
        result = generate_complete_campaign_with_tot(
            pdf_path,
            primary_objective="lead_generation",  # Try: brand_awareness, lead_generation, drive_sales
            brand_tone="casual_friendly"         # Try: expert_authoritative, casual_friendly, urgent_action
        )
    except ValueError as e:
        print(f"\n❌ VALIDATION ERROR: {str(e)}")
        print("\n💡 Check your input parameters and try again.")
        exit(1)
    except RuntimeError as e:
        print(f"\n❌ PROCESSING ERROR: {str(e)}")
        print("\n💡 This may be due to LLM response issues or PDF reading problems.")
        exit(1)
    except FileNotFoundError as e:
        print(f"\n❌ FILE ERROR: {str(e)}")
        print("\n💡 Check the PDF file path.")
        exit(1)
    except Exception as e:
        print(f"\n❌ UNEXPECTED ERROR: {str(e)}")
        print("\n💡 Please check your environment and API keys.")
        exit(1)

    print("\n" + "=" * 50)
    print("📊 COMPLETE CAMPAIGN RESULTS")
    print("=" * 50)

    # Extract campaign data
    campaign_data = result.get('campaign_results',
{})
    concept_card = campaign_data.get('concept_card',
{})
    headlines_with_images = campaign_data.get('headlines_with_images',
[])
    metadata = campaign_data.get('metadata',
{})

    # Display concept card
    if concept_card:
        print(f"\n📋 STRATEGIC CONCEPT CARD:")
        print(f"   Core Idea: {concept_card.get('core_idea', 'N/A')}")
        print(f"   Market Insight: {concept_card.get('insight', 'N/A')}")
        print(f"   Execution: {concept_card.get('execution', 'N/A')}")
        print(f"   Audience Relevance: {concept_card.get('relevance', 'N/A')}")
        print(f"   Key Benefits: {', '.join(concept_card.get('key_benefits', [])[:2])}...")
        print(f"   Competitive Edge: {concept_card.get('competitive_edge', 'N/A')}")

    # Display generation settings
    print(f"\n🎯 GENERATION SETTINGS:")
    print(f"   Architecture: {metadata.get('architecture', '3-step')}")
    print(f"   Primary Objective: {PRIMARY_OBJECTIVES.get(metadata.get('primary_objective', ''), {}).get('name', 'N/A')}")
    print(f"   Brand Tone: {BRAND_TONES.get(metadata.get('brand_tone', ''), {}).get('name', 'N/A')}")
    print(f"   Temperature Used: {metadata.get('temperature_used', 'N/A')}")

    # Display Tree of Thoughts metadata if available
    tot_metadata = metadata.get('tot_metadata',
{})
    if tot_metadata:
        print(f"\n🌳 TREE OF THOUGHTS STATISTICS:")
        print(f"   Branches Proposed: {tot_metadata.get('total_branches_proposed', 'N/A')}")
        print(f"   Branches Expanded: {tot_metadata.get('branches_expanded', 'N/A')}")
        print(f"   Total Headlines Generated: {tot_metadata.get('total_headlines_generated', 'N/A')}")
        print(f"   Final Selection: {tot_metadata.get('final_selection', 'N/A')}")

        # Show branch exploration details if available
        branches_data = result.get('campaign_results',
{}).get('metadata',
{}).get('branches_explored',
{})
        if branches_data and 'branches' in branches_data:
            print(f"   Creative Approaches Used:")
            for branch in branches_data['branches'
]:
                approach = branch.get('approach', 'Unknown')
                print(f"      - {approach}: {branch.get('direction', 'N/A')}")

        evaluations = result.get('campaign_results',
{}).get('metadata',
{}).get('branch_evaluations',
{})
        if evaluations and 'recommended_branches' in evaluations:
            print(f"   Selected Branches: {', '.join(evaluations['recommended_branches'])}")

    # Display headlines with image concepts
    if headlines_with_images:
        print(f"\n✨ HEADLINES WITH IMAGE CONCEPTS:")
        for item in headlines_with_images:
            index = item.get('index',
0)
            headline = item.get('headline', 'N/A')
            char_count = item.get('character_count',
0)
            image_status = item.get('image_status', 'unknown')

            status_icon = "✅" if image_status == "success" else "❌"
            print(f"   {index:2d}. {headline} ({char_count} chars) {status_icon}")

            # Show image concept details if successful
            if image_status == "success" and 'image_concept' in item:
                concept = item['image_concept'
]
                method = item.get('creative_method', 'Unknown')
                full_visual = concept.get('visual', 'N/A')
                benefit_integration = concept.get('benefit_integration', 'N/A')
                coral_accent = concept.get('coral_accent', 'N/A')
                instant_understanding = concept.get('instant_understanding', 'N/A')

                print(f"       🎨 Method: {method}")
                print(f"       👁️  Visual: {full_visual}")
                print(f"       🔗 Benefit: {benefit_integration}")
                print(f"       🟠 Coral Accent: {coral_accent}")
                print(f"       💡 Insight: {instant_understanding}")
                
                    
            elif image_status != "success":
                error = item.get('image_error', 'Unknown error')
                print(f"       ❌ Error: {error[:50]}...")

        # Generate actual images from the concepts
        print(f"\n🖼️ GENERATING ACTUAL IMAGES FROM CONCEPTS...")
        print("=" * 60)
        images_generated = generate_images_from_concepts(headlines_with_images)
        
        # Update headlines_with_images with actual image paths
        for i, item in enumerate(headlines_with_images):
            if i < len(images_generated):
                item.update(images_generated[i])

        print(f"\n📈 PERFORMANCE SUMMARY:")
        total_headlines = metadata.get('total_headlines',
0)
        successful_headlines = metadata.get('successful_headlines',
0)
        successful_images = metadata.get('successful_images',
0)
        image_success_rate = metadata.get('image_success_rate', '0%')
        methods_used = metadata.get('creative_methods_used',
{})

        print(f"   Total Headlines: {total_headlines}")
        print(f"   Successful Headlines: {successful_headlines}")
        print(f"   Successful Images: {successful_images}")
        print(f"   Image Success Rate: {image_success_rate}")

        if methods_used:
            methods_str = ', '.join([f'{method
    }({count
    })' for method, count in methods_used.items()
])
            print(f"   Creative Methods: {methods_str}")

        # Character compliance (from headlines)
        char_counts = [item.get('character_count',
    0) for item in headlines_with_images
]
        if char_counts:
            avg_chars = sum(char_counts) / len(char_counts)
            max_chars = max(char_counts)
            min_chars = min(char_counts)
            compliance_rate = sum(1 for count in char_counts if count <= 30) / len(char_counts) * 100

            print(f"   Character Range: {min_chars}-{max_chars} (avg: {avg_chars:.1f})")
            print(f"   30-Char Compliance: {compliance_rate:.0f}% ({'✅' if compliance_rate >= 80 else '⚠️' if compliance_rate >= 60 else '❌'})")

    else:
        print("\n❌ ERROR: No campaign data generated")
        print(json.dumps(result, indent=2))

    print("\n" + "=" * 50)
    print("🔄 To try different combinations, modify the parameters above:")
    print("   primary_objective: brand_awareness, lead_generation, engagement, drive_sales, customer_retention, talent_acquisition")
    print("   brand_tone: expert_authoritative, professional, casual_friendly, trendy_hip, fun_playful, urgent_action")
    print("=" * 50)
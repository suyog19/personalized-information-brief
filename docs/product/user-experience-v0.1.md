# User Experience Contract v0.1

**Status:** Accepted product/UX baseline  
**Recorded:** 7 October 2026  
**Scope:** Initial web experience before Responsibility #2

## 1. Purpose

Define the first user-facing experience without exposing internal architecture or terminology.

The interface is for ordinary users. It must describe what users want to do, not how the system works.

## 2. Core UX principles

1. **Plain language first.** Do not expose internal terms such as PII, Intent, CanonicalIntent, Agent, Runtime, Candidate, revision, workflow or handoff.
2. **Mobile first.** Design for approximately 360–430 px widths first and progressively enhance for tablets and desktops.
3. **Single-page application.** Authentication state and in-app navigation determine the visible view.
4. **Authentication before use.** Anonymous users may see the landing page but cannot create, view, edit or delete saved information needs.
5. **Natural language over forms.** Users describe what they want in ordinary language. Do not require structured forms for topic, frequency, sources, filters or categories.
6. **Hide technical state.** Show only status that helps the user decide what to do next.
7. **Do not over-promise capability.** Responsibility #1 can capture and canonicalize what the user wants to know. Until downstream fulfilment exists, the UI must not claim that ongoing monitoring or delivery is active.
8. **Simple by default.** If a concept is not necessary for the user's task, do not show it.

## 3. v0.1 scope

The first version supports:

- landing;
- sign in;
- authenticated home;
- create a saved information need;
- list saved information needs;
- view details;
- edit using natural language;
- delete/remove from the user's active list;
- clarification when Responsibility #1 needs user input;
- loading, empty and error states.

Feedback, result feeds, notifications, dashboards, source controls, advanced scheduling, sharing, teams and developer diagnostics are deferred.

## 4. Top-level journey

~~~text
Anonymous
  -> Landing
  -> Sign in
  -> Home

Authenticated
  -> Home
     -> Create
     -> Open item
        -> View
        -> Edit
        -> Delete
~~~

No onboarding wizard is required in v0.1.

## 5. Landing

The landing page should answer:

1. What does this help me do?
2. What kinds of things can I ask for?
3. How do I start?

Suggested copy:

> Stay informed about what matters to you.

> Tell me what you'd like to follow. I'll help capture exactly what you want to know.

Examples may include:

- Important developments in deep learning
- Marathi plays coming to Pune
- Changes in home loan interest rates

Primary action:

> **Sign in**

Do not show an enabled composer before sign-in.

## 6. Authentication

Use the existing shared platform IAM.

The product must not create a second username/password system.

After successful sign-in, take the user directly to Home.

Authentication mechanics, tokens, user IDs and tenant IDs are not user-facing concepts.

## 7. Home

The primary action is a natural-language composer.

Suggested prompt:

> **What would you like to follow?**

Alternative helper text:

> Tell me what you're interested in.

Below it, show:

> **Things I follow**

Each list item should contain only useful user-facing information, for example:

~~~text
Deep learning developments
Weekly
>

Marathi plays in Pune
As they appear
>
~~~

Until downstream fulfilment exists, avoid labels such as **Active**, **Keeping watch**, or **I'm monitoring this**. A frequency may be shown only when it is part of the captured user requirement.

### Empty state

~~~text
Things I follow

Nothing here yet.

Tell me something you'd like to follow above.
~~~

## 8. Create

The user enters natural language, for example:

> Keep me updated about important developments in deep learning.

If Responsibility #1 has enough information, save the information need and confirm plainly:

> **Saved.**

> I've captured what you'd like to follow.

If more information is needed, continue conversationally.

Example:

> How often would you like updates?

Options can be shown when Responsibility #1 supplies reliable bounded choices:

- Daily
- Weekly
- Only when something important happens

Allow free text where appropriate.

Never show internal states such as WAITING_FOR_USER.

## 9. Clarification

Clarification should feel like a normal conversation.

Prefer:

> How often would you like updates?

Avoid:

> Canonicalization requires additional information.

Questions should be short, consequential and limited. The UI should not invent additional questions beyond those produced by the product/application layer from Responsibility #1.

## 10. Details

The details view should show what the system understands the user wants.

Example:

~~~text
< Back

Deep learning developments

Keep me updated every week about important
developments in deep learning, especially
research breakthroughs and important new tools.

How often
Weekly

[Edit]

----------------
Delete
~~~

Do not show:

- internal IDs;
- run IDs;
- revisions;
- raw JSON;
- model/provider names;
- token or cost data;
- execution traces;
- architecture terminology.

## 11. Edit

Editing is natural-language-first.

The user may edit the current description or describe a change, for example:

> Focus only on research breakthroughs and important new tools.

The edit flow may complete immediately or ask clarification.

The UI must not expose whether the backend implemented this as a canonical revision, reassessment or another internal mechanism.

## 12. Delete

User-facing meaning:

> Remove this from the things I follow.

Confirmation:

~~~text
Remove this?

Deep learning developments

It will no longer appear in your list.

[Keep it]   [Remove]
~~~

The UI contract does **not** require physical deletion of canonical history, audit records or provenance. Backend retention/deletion semantics remain governed by domain, security and privacy policy.

## 13. User-facing states

Use only states that help the user.

Recommended UI states:

- WORKING
- NEEDS_INPUT
- SAVED
- ERROR

These are presentation states, not Runtime states.

Suggested language:

- WORKING -> "Working on it…"
- NEEDS_INPUT -> show the clarification question
- SAVED -> "Saved"
- ERROR -> "Something went wrong. Please try again."

Do not expose framework or provider errors.

## 14. Mobile-first behaviour

Requirements:

- design from ~360 px width upward;
- no permanent sidebar on phones;
- no horizontal scrolling;
- touch targets approximately 44 px or larger;
- readable typography and spacing;
- composer easy to reach;
- support phone, tablet, laptop and desktop sizes;
- constrain content width on large screens;
- avoid unnecessary modals.

Desktop should use extra space without creating a different mental model.

## 15. Accessibility

v0.1 should support:

- semantic HTML;
- keyboard navigation;
- visible focus states;
- labelled controls;
- sufficient contrast;
- scalable text;
- screen-reader-friendly actions;
- no meaning conveyed by colour alone.

## 16. Profile/account surface

Keep it minimal:

~~~text
User name

Account
Sign out
~~~

Do not add placeholder settings.

## 17. Product vocabulary

Prefer:

- What would you like to follow?
- Things I follow
- Saved
- Needs your input
- Edit
- Remove
- How often?

Avoid:

- PII
- Intent
- Canonical
- Agent
- Runtime
- Candidate
- Workflow
- Revision
- Signal
- Handoff

## 18. Acceptance journey

A successful v0.1 UX should allow a normal user to:

1. open the application on a phone;
2. understand the landing page without explanation;
3. sign in;
4. arrive at Home;
5. describe what they want to follow;
6. answer clarification if needed;
7. see the saved item in their list;
8. open it and understand what was captured;
9. edit it in natural language;
10. remove it;
11. sign out.

The user should not need to understand any internal system concept to complete this journey.

## 19. Governing test

Whenever deciding whether to expose something, ask:

> **Does the user need this to achieve what they came here for?**

If not, keep it behind the product boundary.

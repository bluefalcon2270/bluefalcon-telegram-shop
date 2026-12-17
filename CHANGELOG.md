# Changelog

All notable changes to this project will be documented in this file.

## [v4.9] - 2026-12-17
### Changed
- Updated `.agents/AGENTS.md` to reference `d:\Dev\Github\BlueFalcon\00- Project Rules\AGENTS.md`.
- Bumped version to `v4.9` across `VERSION` and README badge.

## [v4.8] - 2026-12-15
### Changed
- Renamed project from **BlueFalcon Telegram Bot** to **BlueFalcon Telegram Shop** (`bluefalcon-telegram-shop`).
- Updated bootstrap installer/repo URLs, CLI header banner, `VERSION`, and README badge.

## [v4.7] - 2026-08-23
- Improved Markdown spacing in the README.md 'How to Use' section to give the code block more visual breathing room.

## [v4.6] - 2026-08-23
- Fixed case-sensitivity bug in README.md that caused the preview image (`Screenshot.png`) to break on GitHub.

## [v4.5] - 2026-08-23
- Fixed legacy `bluefalcon-bot-manager` references in `install.sh` to correctly point to the `BlueFalcon Telegram Bot` (`bluefalcon-telegram-bot`) repository.

## [v4.4] - 2026-08-23
- Standardized project name, README, and common files structure.

## v4.3.0 (Full Bug Fix Pass):
- Fixed missing `admin_btn_add_product` / `admin_btn_add_faq` locale keys (buttons showed raw key name).
- Fixed $0 and negative receipt amounts being accepted; now properly rejected with a localized error.
- Fixed last hardcoded English error string in receipt amount input — now fully localized.
- Fixed FAQ button showing `...` on questions shorter than 20 characters.
- Fixed FA order history showing "Toman" when system operates in dollars ($).
- Fixed admin receiving their own broadcast message.
- Fixed `bluefalcon.sh` stop not using `|| true` in toggle, which could abort the script.
- Fixed `bluefalcon.sh` uninstall leaving behind the bot token and logs (security fix).
- Added SIGKILL fallback in `bluefalcon.sh` stop if SIGTERM doesn't work within 3 seconds.
- Added product-existence guard on all product edit callbacks to prevent acting on stale state.
- Added `else` feedback branch when deleting an already-deleted product or FAQ.
- Fixed fragile `temp_data` mutation by passing `dict()` copies to `set_user_state`.
- **New:** Admin receives a startup notification every time the bot starts.
- **New:** Users are automatically notified when admin manually updates their balance.
- **New:** Cached `bot.get_me()` at startup — Invite Friend no longer makes a live API call every tap.

## v4.1.0 (Audit Fixes & New Features):
- **Product Delivery**: Products now have a "content" field that is automatically delivered to the buyer upon successful purchase. Products also now support descriptions.
- **Order History**: Added a new menu for users to view their past purchases and orders.
- **Inviter Rewards**: Added an admin-configurable "Invite Bonus". When a referred user makes a purchase, their inviter automatically receives the bonus balance.
- **Improved Receipt Flow**: Users are now prompted to enter the amount they transferred *before* submitting their receipt ID, allowing admins to approve the exact amount accurately.
- **Bug Fixes**: 
  - Fixed language selection never appearing for new users.
  - Fixed the card number ignoring admin config.
  - Fixed blocking broadcast by moving it to a background thread.
  - Fixed fragile ID extraction in admin handlers.
  - Added `/cancel` command to escape stuck admin states.
  - Fixed balance able to go negative during manual deductions.
  - Added empty-state messages for Products and FAQs.
  - Fixed `bluefalcon.sh` having Windows line endings.
  - Added `answer_callback_query` to prevent buttons from spinning infinitely.

## v4.0.0 (Ultimate Admin Panel Overhaul):
- **Dynamic Configuration**: Removed hardcoded text from `locales.py`. The Welcome message, Card details, and Support handle can now be edited dynamically directly from the Admin Panel.
- **Bot Statistics**: Added a new dashboard showing total users, system balance, active products, and FAQs.
- **Manage Users**: Added the ability to search for any user by their Telegram ID, view their profile, and manually add or deduct funds from their balance.
- **Broadcast System**: The admin can now broadcast a global message to all users in the database at once.
- **Nested Menus**: Cleaned up the Admin Panel into organized sub-menus. Products and FAQs now have dedicated nested menus where they can be added, edited (name/price/question/answer), and removed.
- **Enhanced State Machine**: Expanded the FSM in `main.py` with 13 new `WAIT_` states to handle dynamic text input for the new admin features.

## v3.7.1 (Hotfix):
- Fixed a callback routing bug where the `menu_admin` button was being incorrectly passed to the user callback handler instead of the admin callback handler, causing the Admin Panel to not open.

## v3.7.0 (Menu Restructure & Language Settings):
- Streamlined the Main Menu by moving "Increase Balance" (formerly Add Funds) and "Invite Friend" into the "My Account" section.
- Added a dedicated "Change Language" (🌍) button inside the "My Account" menu, allowing users to toggle between English and Persian at any time.

## v3.6.0 (Unified Interface Rewrite):
- Removed the separate top welcome message block entirely.
- Merged the rich welcome text directly into the main menu inline keyboard block. This guarantees the message bubble is wide enough to frame the menu perfectly.
- Replaced the top message with a discrete, tiny "✅ System Ready" notification that invisibly carries the bottom persistent keyboard, solving the Telegram keyboard limitation.

## v3.5 (Rich UI & Centralized Versioning):
- Transformed the short Telegram welcome messages into rich, multi-line marketing text. This naturally widens the message bubble to perfectly frame the inline menu grid below it.
- Implemented a centralized versioning architecture. A master `VERSION` file now dictates the version number for all Bash scripts and the Python bot simultaneously.
- Created `bump_version.sh` utility to automate version bumps and changelog entry generation.

## v3.4 (Telegram Bot UI Optimization & Language Selection):
- Restored the initial language selection prompt (English/Persian) when new users send `/start`.
- Deeply optimized the Telegram inline keyboard layouts to be perfectly symmetrical using explicit `row()` configurations.
- Re-balanced emojis and text lengths across `locales.py` to ensure unified visual weight on all platforms.
- Bumped Python bot core logger version to V3.1.

## v3.3 (Installer UI Parity & Sub-menu Refactor):
- Upgraded `install.sh` to use robust array-based braille spinner matching `bluefalcon.sh` and toolkit aesthetics.
- Fixed unicode rendering bug causing broken characters `[  ]` during installation process.
- Stripped all rounded borders (`╭─ ╰─`) from sub-menus (Configure, View Logs) to match minimalist toolkit aesthetic.
- Switched all UI prompts to `read -rp` to explicitly require Enter key confirmation, disabling auto-catch on paste.

## v3.2 (Ultimate Toolkit UI Parity):
- Redesigned Bash terminal menus to be a 1:1 replica of the `bluefalcon-ultimate-toolkit` aesthetic.
- Replaced rounded menu borders with classic `=` horizontal banners.
- Adjusted option numerical formatting and prompt styles for maximum simplicity.
- Striped terminal status indicators to purely text-based (no bullets) for cleaner look.

## v3.1 (Complete Architectural Overhaul & UI Upgrades):
- Separated Python codebase into a professional `src/` directory.
- Converted `bluefalcon.sh` into a lightweight, pure Bash Terminal Manager.
- Updated `install.sh` to use standard `git clone` for robust deployment.
- Redesigned Telegram texts for absolute minimalism, brevity, and modern aesthetic.
- Split bot logic into modular `bot_handlers.py`, `admin_handlers.py`, and `locales.py`.
- Integrated beautiful animated braille spinner `(⠋ ⠙ ⠹)` into the bash manager for loading tasks.
- Streamlined Terminal Menu UI with vertical list formatting and fixed rendering bugs.

v2.1.1 (Fix)

v2.1 (UI Overhaul & FAQ):
- Transitioned main bot navigation from Reply Keyboard to Inline Keyboard menus.
- Bottom keyboard now only contains Main Menu and Restart Bot.
- Redesigned "My Account" to show all stats in a clean inline message.
- "Invite Friend" sub-menu now explicitly shows copyable link, total invited, and invited with purchases.
- Dynamic FAQ System added: users can browse FAQs inline, admins can manage them via panel.
- Card-to-Card Receipt Validation: Users now submit a Receipt ID upon transfer, sending an approval card to the admin for 1-click automated balance crediting.
- Terminal UI styling fixed to prevent visual breakage and options streamlined.

v2.0 (Complete Professional Rewrite):
- Full ground-up rewrite of Python bot with clean FSM state machine architecture.
- Beautiful bilingual (EN/FA) welcome screen with shop logo on /start.
- Separate Start, Stop, Restart options in the terminal manager menu.
- Terminal menu shows live bot status (RUNNING/STOPPED) with PID.
- Buy flow: balance-only checkout with instant purchase confirmation.
- Add Funds menu shows only configured methods (card/link/both).
- Admin Panel: added View Users, Set Tagline, improved product management.
- Support desk: admin reply routing works from any reply-to context.
- Referral/affiliate commission system fully integrated.
- Auto-return after Start/Stop/Restart (no Enter required).
- All admin actions return to Admin Panel automatically.
- Separated bot log (/var/log/bluefalcon-bot.log) from script log.

v1.8:
- add Mass Broadcast System to send text and photo messages to all users.
- add Rich Products feature (Products now support photos and descriptions).
- add In-Bot Support Desk (users message bot, admin replies natively via Telegram forwarding).
- add Manage Products admin menu to view and delete products.
- upgrade product UI layout to display rich media and captions cleanly.

v1.7:
- add Mandatory Channel Join (Force Join) feature to enforce channel subscriptions.
- add Affiliate Marketing Engine with unique referral links.
- add automatic percentage-based commission payouts to Bot Balance on successful referrals.
- upgrade Admin Panel to configure Force Join Channel ID and Affiliate Commission %.
- expand My Account menu to securely generate and display unique invite deep-links.

v1.6:
- add Shop Name and Shop Logo management to Telegram Admin Panel.
- upgrade Admin Panel to use a conversational state machine (step-by-step inputs) instead of comma-separated strings.
- overhaul Bash terminal UI into a smart dashboard with real-time Bot Status.
- simplify Bash menu to "Install Bot", "Start/Stop Toggle", and "Logs".
- merge API token configuration securely into the "Install Bot" process.

v1.5:
- add fully-featured E-Commerce system generated directly by Bash.
- add Admin Panel for bot owners to manage products, settings, and deliver purchases.
- add User Wallets (Balance) and Phone Number collection.
- add manual and automatic payment workflows.
- add User Purchase History to track delivered items via Payment IDs.

v1.4:
- add dual-language support (English and Persian) to the generated Telegram bot.
- add Small Online Shop default template layout with bilingual reply keyboards.
- remove simple terminal menu configurator to support the more advanced JSON-based bilingual template.

v1.3:
- add CHANGELOG.md file to track all versions and script updates.
- fix script version consistency across `README.md`, `install.sh`, and `bluefalcon.sh`.

v1.2:
- add fully autonomous bot generation directly from the bash script.
- add dynamic `pyTelegramBotAPI` bot generation logic inside `/opt/bluefalcon-bot/`.
- add interactive terminal UI menu option to customize Telegram bot's keyboard buttons on the fly.
- remove the need for users to manually clone or upload bot files.
- fix project naming to "BlueFalcon Telegram Bot" across all scripts and documentation.

v1.1:
- Initial release of BlueFalcon Bot Manager.

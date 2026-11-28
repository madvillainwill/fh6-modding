<#
.SYNOPSIS
  The vibecheck mod menu: install or remove what's in .\mods, one key per mod. Install-Mods.cmd
  opens it. Every install shows a dry-run preview and asks first, and everything goes through
  Deploy-Mod.ps1 / Restore-Vanilla.ps1, so originals get backed up and any change can be undone.
  Installed mods are re-checked against the game folder every time the menu draws, because a
  game repair or update will quietly undo them; those show up as "needs reinstall".
  P applies a whole profile from mods\profiles.json, K goes back to known-good.
  The menu speaks the PC's display language when scripts\lang has a file for it (Language in
  fh6.config.psd1, or FH6_LANG to try one out); Deploy-Mod / Restore-Vanilla output stays English.
#>
[CmdletBinding()]
param(
    [string]$ConfigPath,
    [string]$ModsPath,
    # Non-interactive modes for the window installer (scripts\Install-Gui.ps1); each runs once and exits.
    [switch]$ListJson,          # mods, states, sections, profiles and the UI text as JSON on stdout
    [string]$PlanJson,          # selection file -> what applying it would do, as JSON
    [string]$ApplySelection,    # selection file -> do it (same steps as a profile, no questions)
    [switch]$Fix,               # reinstall everything a repair / update undid (F)
    [switch]$RemoveAll,         # restore every installed mod (U)
    [switch]$NextTheme,         # next loading-screen theme (T)
    [string]$SetTheme,          # that loading-screen theme by name (the window's theme dropdown)
    [string]$SetScreen,         # screen preset by name (the window's screen dropdown)
    [ValidateSet('hud','pause','pause-preloaded','classic-soft')][string]$SetMapArt, # driving minimap artwork; camera and overlays stay attached
    [string]$SetAngle,          # minimap camera angle by name (the window's angle dropdown)
    [string]$SetRoads,          # minimap road width by name (the window's road dropdown)
    [string]$SetMarker,         # minimap marker by name (the window's marker dropdown)
    [string]$SetLayout,         # minimap layout by name (the window's layout dropdown)
    [string]$SetNight,          # map mode by name (the window's dropdown)
    [string]$SetCompass,        # compass strip Off/On (the window's dropdown)
    [string]$SetArrowSize,      # player arrow size on the minimap (the window's dropdown)
    [ValidateSet('Classic')][string]$SetCustomHud, # main VML's single custom minimap preset
    [string]$SetWheelspin,      # wheelspin speed (the window's dropdown)
    [string]$SetFx,             # HUD effects pack by name (the window's FX dropdown)
    [string]$SetFxIntensity,    # HUD effects strength 0-100 (the window's slider)
    [string]$SetEventScore,     # where the event score box sits, by name (the window's dropdown)
    [string]$SetUiScale,        # the game's User Interface Scale in % (the window's UI scale dropdown)
    [switch]$Progress,          # with the modes above: print '@@progress n/total' lines a window turns into a filling bar
    [string]$JsonOut            # with -ListJson / -PlanJson: write the JSON to this file (UTF-8) instead of stdout
)
$ErrorActionPreference = 'Stop'
# Not a param() default: in Windows PowerShell 5.1 $PSScriptRoot is still empty there.
if (-not $ModsPath) { $ModsPath = Join-Path (Split-Path $PSScriptRoot -Parent) 'mods' }
. "$PSScriptRoot\FH6.Common.ps1"
$cfg = Get-FH6Config $ConfigPath
$cfgArgs = @{}
if ($ConfigPath) { $cfgArgs.ConfigPath = $ConfigPath }

# ---- menu text ----
# Everything the menu says goes through L 'key' [args], which formats with -f. English lives
# right here and stays the default; scripts\lang\<code>.json overrides it key by key, so a
# missing key or a broken file just means English for that line. Keep this file pure ASCII:
# Windows PowerShell 5.1 reads a BOM-less script as ANSI, so anything else goes in the JSON.
$English = @{
    preview_header       = 'Preview (nothing is changed yet):'
    hdr_install          = '== Install {0} =='
    hdr_reinstall        = '== Reinstall {0} =='
    hdr_update           = '== Update {0} =='
    hdr_switch           = '== Switch {0} -> {1} =='
    hdr_remove           = '== Remove {0} =='
    hdr_profile          = '== Profile: {0} =='
    ask_install          = 'Install {0}?'
    ask_reinstall        = 'Reinstall {0}?'
    ask_switch           = 'Switch to {0}?'
    ask_remove           = 'Remove {0} and restore the original files?'
    ask_profile          = 'Apply profile {0}?'
    ask_remove_all       = 'Remove ALL installed mods and restore originals?'
    skipped              = 'Skipped.'
    update_ready         = 'A newer build of this mod is ready:'
    update_keeps         = 'Your game''s original backups are kept; only the mod''s own files are swapped for the new ones.'
    update_dropped       = 'Files the new build no longer has go back to the game''s originals.'
    reinstall_why        = 'A game repair or update undid part of this mod, or a newer build is ready:'
    reinstall_note       = 'Files the game changed are treated as its new originals and backed up again before the mod''s copy goes back in.'
    issue_missing        = 'missing'
    issue_changed        = 'changed'
    issue_updated        = 'updated'
    issue_new            = 'new'
    issue_removed        = 'removed'
    blockers_head        = '{0} changes files that {1} already changed:'
    blockers_fix         = 'Remove {0} first (pick it by number), then try again. Nothing was changed.'
    blockers_update      = '{0} has an update waiting that no longer ships these files. Press F to update it, then try again. Nothing was changed.'
    switch_cant          = '{0} can''t be installed: {1}'
    switch_kept          = 'Nothing was changed; {0} stays installed.'
    switch_explain       = 'These are two versions of the same mod; only one can be installed. {0} is removed (originals restored), then {1} is installed.'
    switch_not_removed   = '{0} couldn''t be removed completely (see above), so {1} was not installed.'
    switch_failed        = 'Installing {0} failed: {1}'
    switch_recover       = '{0} was already removed. Fix the problem, then pick {1} or {0} to install it.'
    profiles_bad         = 'profiles.json can''t be read: {0}'
    plan_remove          = 'remove'
    plan_switch          = 'switch'
    plan_install         = 'install'
    plan_reinstall       = 'reinstall'
    plan_unknown         = '{0} isn''t in mods\ (skipped)'
    plan_nothing         = 'Already set up like this. Nothing to do.'
    close_game_first     = 'Close Forza Horizon 6 first. Nothing was changed.'
    bake_failed          = 'Couldn''t apply {0}: {1}'
    python_missing       = 'Python wasn''t found, so {0} wasn''t applied.'
    set_pending          = 'Saved. Forza is running, so it goes in when you close the game and press Fix.'
    profile_done         = 'Profile {0} is in place.'
    profile_left         = 'Not everything went through; still to do:'
    no_profiles          = 'No profiles (mods\profiles.json).'
    profiles_title       = 'profiles'
    profile_current      = 'what you have now'
    prompt_profile       = 'Profile number (add ! to skip the question, Enter = back)'
    no_such_profile      = 'No profile with that number.'
    theme_repo_only      = 'Loading themes only work on the repo''s own mods folder.'
    theme_no_mod         = 'VCCC-LoadingScreens isn''t in mods\.'
    theme_none           = 'No themes (tools\storyboards\*.json).'
    theme_now            = 'Loading theme: {0} (normal loads play {1})'
    theme_game_running   = 'Game is running: press F after closing it to swap the file in.'
    tips_failed          = 'Couldn''t rebuild the loading tips, so the ones already there stay.'
    theme_swap           = 'Swapping {0} into the {1} slot...'
    theme_swap_failed    = 'Couldn''t swap {0} in. Is it rendered? (tools\render_theme.ps1)'
    stopped              = 'Stopped: {0}'
    tagline              = 'FH6 mod installer  //  install, remove, revert: one key each'
    game_path            = 'game: {0}'
    game_running         = 'Forza Horizon 6 is running. Close it before installing or removing mods.'
    tier_core            = 'core'
    tier_big             = 'big stuff'
    tier_visual          = 'visual tweaks'
    tier_qol             = 'qol + extras'
    tier_experimental    = 'experimental (not confirmed in game yet)'
    label_installed      = '[installed]'
    label_update         = '[update ready]'
    label_broken         = '[needs reinstall]'
    label_available      = '[ -- ]'
    tag_option           = 'option for {0}'
    tag_optin            = 'opt-in'
    tag_experimental     = 'experimental'
    tag_retired          = 'retired'
    retired_hint         = 'no longer offered: pick it to remove it (originals restored)'
    retired_hint_variant = 'no longer offered: pick it to remove it (originals restored); or pick {0} or another version of it to switch'
    retired_steps_aside  = '{0} is retired and {1} now ships its files, so {0} comes off first (originals restored).'
    alt_hint             = 'alternative to {0} (installed): pick it to switch'
    n_updated            = '{0} file(s) changed in the mod since you installed it'
    n_undone             = '{0} file(s) undone by a game repair or update'
    legend_number        = 'number = install / remove / reinstall that mod;  1B = pick option B of mod 1'
    menu_using           = 'using {0}'
    pick_option          = '{0}: which one? {1} (X = remove, Enter = cancel)'
    legend_list          = '1, 3, 9 = install several at once; 9! = no questions for that one (1!, 3!, 9! = none at all)'
    multi_already        = '{0} is already installed.'
    multi_same_group     = '{0} skipped: another version of it is earlier in your list.'
    legend_all           = 'A = install all not-installed (skips options)    A! = same, no questions    U = remove all    Q = quit'
    legend_profiles      = 'P = profiles (best / everything / performance / known-good)    K = back to known-good'
    legend_theme         = 'T = next loading theme (now: {0})'
    legend_fix           = 'F = reinstall/update the {0} that need it    F! = same, no questions'
    prompt_choice        = 'Choice'
    no_such_mod          = 'No mod with that number.'
    prompt_broken        = '{0} needs reinstalling. R = reinstall, X = remove it, anything else = back'
    no_known_good        = 'No "known-good" profile in mods\profiles.json.'
    unknown_choice       = 'Unknown choice.'
    # window installer (scripts\Install-Gui.ps1)
    gui_checking         = 'Checking your mods...'
    scan_hint            = 'Heads up: each time it opens, the app checks every installed mod file against its backup of the game''s originals, so it knows what is up to date and what a game update changed. More mods = a longer check.'
    status_check         = 'Checking {0} ({1} of {2})'
    status_remove        = 'Removing {0} and putting the game''s files back'
    status_switch        = 'Switching {0} to {1}'
    status_update        = 'Updating {0}'
    status_install       = 'Installing {0}: backing up the game''s files first'
    gui_applying         = 'Verifying & Applying'
    gui_apply_backups    = 'Verifies vanilla files are backed up before applying changes'
    gui_cat_menus        = 'Menus'
    gui_cat_map          = 'Map & HUD'
    gui_cat_look         = 'Look'
    gui_cat_sound        = 'Sound'
    gui_cat_startup      = 'Startup & loading'
    gui_cat_other        = 'Other'
    gui_cat_base         = 'Base mods'
    gui_cat_options      = 'Mods with options'
    gui_off              = 'Off'
    gui_standard         = 'Standard'
    gui_on_count         = '{0} on'
    gui_installed        = 'Installed'
    gui_update           = 'Update ready'
    gui_broken           = 'Needs reinstall'
    gui_not_installed    = 'Not installed'
    gui_experimental     = 'experimental'
    gui_profile          = 'Load a profile...'
    gui_profile_save     = 'Save profile'
    gui_profile_name     = 'Profile name'
    gui_profile_saved    = 'Saved profile "{0}".'
    gui_profile_exists   = 'A profile named "{0}" already exists.'
    gui_profile_save_failed = 'Could not save the profile. {0}'
    gui_apply            = 'Apply changes'
    gui_apply_n          = 'Apply {0} changes'
    gui_update_n         = 'Install {0} updates'
    gui_on_apply         = 'on Apply'
    gui_fix              = 'Fix after game update ({0})'
    gui_remove_all       = 'Remove all'
    gui_theme            = 'Loading theme'
    gui_advanced         = 'Text menu'
    gui_refresh          = 'Refresh'
    gui_log              = 'Log'
    gui_confirm_title    = 'Apply these changes?'
    gui_ok               = 'ViBECHECK'
    gui_cancel           = 'Nah'
    gui_close_after      = 'Finishing the changes first; the window closes by itself when they are done.'
    gui_patience         = 'Can take a few minutes while the app backs up and verifies your vanilla files before installing anything new, so restoring or uninstalling later is easy.'
    gui_game_running     = 'Forza Horizon 6 is running. Close it to install or remove mods.'
    gui_working          = 'Working... keep the game closed.'
    gui_done             = 'Done.'
    gui_success          = 'SUCCESS!'
    gui_check_log        = 'CHECK THE LOG'
    gui_click_close      = 'Left click anywhere to close, right click to return to menu'
    gui_retro            = 'ViBECiTY'
    gui_nightdrive       = 'NiGHTDRiVE'
    gui_vml              = 'VML'
    gui_seasons          = 'VML-Seasons'
    credits_button       = 'Credits'
    credits_sub          = 'Some of our mods grew out of these creators'' public work. Go show them love on Nexus.'
    credits_hint         = 'Click a name to open their page. Hover to hold the roll. Esc closes.'
    credits_close        = 'Close'
    gui_season           = 'Season'
    gui_season_winter    = 'Winter'
    gui_season_autumn    = 'Autumn'
    gui_season_spring    = 'Spring'
    gui_season_summer    = 'Summer'
    gui_season_tip       = 'This window''s season: snow in winter, falling leaves in autumn, spring showers, fireworks over a summer night sky. Just the look; nothing changes in the game.'
    retro_normal         = 'Normal window'
    retro_settings       = 'Settings'
    gui_tools            = 'Tools'
    gui_simple_game      = 'Game mods'
    gui_simple_customization = 'Customization'
    gui_simple_black_ice = 'Black Ice menus'
    gui_simple_black_ice_tip = 'Black Ice supplies the custom HUD panels and quick wheelspin pages. Turning it off also turns those switches off.'
    gui_simple_fix_after_apply = 'Apply or refresh your pending changes before running a repair.'
    gui_simple_minimap   = 'Custom minimap and Forza Link'
    gui_simple_minimap_tip = 'Compact HUD, amber chevron, compass, convoy radar and the matching Black Ice HUD panels. Turn it off for the stock minimap.'
    gui_simple_speedo    = 'Minimal speedometer'
    gui_simple_atmosphere = 'Atmosphere'
    gui_simple_spinner   = 'Custom loading logo'
    gui_simple_quick_spins = 'Quick wheelspins'
    gui_simple_quick_spins_tip = 'Skips the wheelspin animation. Uses the Black Ice wheelspin pages.'
    gui_simple_previous_hud = 'Previous HUD setup'
    gui_simple_classic_amber = 'Classic Compact with amber chevron'
    gui_close_log        = 'Close log'
    retro_music_on       = 'Music: on'
    retro_music_off      = 'Music: off'
    retro_quit           = 'Quit'
    retro_keys           = 'UP/DOWN pick   SPACE/ENTER on/off   LEFT/RIGHT version or setting   mouse works too'
    retro_scroll         = 'madvillainwill PRESENTS {1}   ***   CHOOSE YOUR OPTIONS, APPLY, TEST, REPEAT!   ***   RESPECT TO THE CREATORS SOME OF THESE MODS GREW OUT OF: {0}   ***   COMPLETELY OVERHAULED QOL+UI EXPERIENCE - HOW THE GAME SHOULD HAVE SHIPPED   ***   SEE YOU ON THE ROAD   ***'
    gui_looks            = 'Looks'
    gui_drift            = 'Drift'
    gui_cap_apply        = 'Installs and removes what you ticked.'
    gui_cap_fix          = 'Puts mods back after a game update.'
    gui_cap_profile      = 'Ticks a saved set of mods for you.'
    gui_cap_remove_all   = 'Takes every mod out: the game goes back to stock.'
    gui_key_hint         = 'Shortcut: {0}'
    look_keys            = 'UP/DOWN pick   SPACE on/off   LEFT/RIGHT version   Q/E section   mouse works too'
    arcade_select        = 'SELECT YOUR MODS'
    gui_music_disable    = 'Disable music'
    gui_failed           = 'Something went wrong. The log below says what.'
    gui_nothing          = 'Nothing to change.'
    gui_profile_loaded   = 'Profile "{0}" loaded into the list. Check it, then Apply.'
    gui_screen           = 'Screen shape'
    gui_screen_tip       = 'Your screen. It decides where the telemetry table sits (ultrawide screens have spare room at the sides). Keep the game''s HUD scale at 66%.'
    gui_screen_set       = 'Screen set to {0}.'
    gui_angle            = 'Map tilt'
    gui_angle_tip        = 'The minimap camera tilt. The game sets it itself (other tilts looked the same in game), so only the game''s own is left.'
    gui_angle_set        = 'Minimap angle set to {0}.'
    gui_roads            = 'Road width'
    gui_roads_tip        = 'How wide the roads are drawn on the minimap. The game draws them in metres, so up close they look fat next to your arrow. Stock is the game''s width, Snug is three quarters, Balanced is half, Thin is Google-style thin crisp roads.'
    gui_roads_set        = 'Road width set to {0}.'
    gui_marker           = 'Your arrow'
    gui_marker_tip       = 'Your marker on the minimap. Pick the game''s own arrow, a purple or amber chevron, or an amber sports car with optional headlight beams.'
    gui_marker_set       = 'Marker set to {0}.'
    gui_layout           = 'Navi layout'
    gui_layout_tip       = 'How the navi screen is laid out: what sits on the map, how tall it is, the gap to the screen edges and how see-through the glass is. Hover a pick for what it does; experimental ones haven''t been seen in game yet.'
    gui_layout_set       = 'Layout set to {0}.'
    gui_night            = 'Map background'
    gui_night_tip        = 'The glass behind the minimap. Dark mode: our dark night glass all the time. Light mode: no glass, like the game''s own minimap (the frame, boxes and text stay). Auto: no glass by day, the dark glass while your headlights are on (night, bad weather).'
    gui_night_set        = 'Map mode set to {0}.'
    gui_arrowsize        = 'Player arrow size'
    gui_arrowsize_tip    = 'How big the other players'' arrows are on the minimap. Large makes them 1.4x, easier to spot when an estate zooms the map out (the game sends no estate signal, so it is bigger everywhere). Test: not seen in game yet.'
    gui_arrowsize_set    = 'Player arrow size set to {0}.'
    gui_wheelspin        = 'Wheelspins'
    gui_wheelspin_tip    = 'Quick lands every wheelspin and super wheelspin straight away, no wind-up or slow reveal. Vanilla is the full spin.'
    gui_wheelspin_set    = 'Wheelspins set to {0}.'
    opt_wheelspin_vanilla_full_spin = 'The game''s own wheelspin, full spin and reveal.'
    opt_wheelspin_quick      = 'Prizes land straight away.'
    gui_compass          = 'Compass strip'
    gui_compass_tip      = 'A compass strip at the top centre of the screen: heading ticks that slide as you turn, with the arrows that point at players off the minimap copied into it. Experimental: not seen in game yet.'
    gui_compass_set      = 'Compass set to {0}.'
    opt_arrowsize_normal     = 'The arrows as they are.'
    opt_arrowsize_large_1_4x_test = 'Other players'' arrows 1.4x bigger, everywhere. (test)'
    opt_compass_off          = 'No compass strip.'
    opt_compass_on           = 'The compass strip at the top centre, with the off-screen player arrows. (experimental)'
    opt_compass_bars         = 'The compass strip with the people as thick bars instead of dots. (test)'
    gui_uiscale          = 'Game UI scale'
    gui_uiscale_tip      = 'Set this to the User Interface Scale you use in the game''s settings. The minimap, radar, convoy list, speedo and telemetry then keep the size and spot they have at 66%, so they never run off the screen; the game''s own HUD bits still follow your setting.'
    gui_uiscale_set      = 'UI scale set to {0}%.'
    opt_screen_ultrawide_21_9 = 'Ultrawide 21:9 (3840x1600). Telemetry and car select reach out into the side bands.'
    opt_screen_widescreen_16_9 = 'Any 16:9 screen: 1080p, 1440p or 4K.'
    opt_angle_vanilla_tilted_60 = 'The game''s own tilt (60). The one tested with players in estates.'
    opt_roads_vanilla_full_width = 'The game''s own road width.'
    opt_roads_3_4_width      = 'Roads at three quarters width, crisp edges.'
    opt_roads_half_width     = 'Roads at half width, crisp edges.'
    opt_roads_thin_lines     = 'Thin, crisp roads, Google style.'
    opt_marker_vanilla_green_dots = 'The game''s own arrow. It squashes with the tilt and shrinks in estates.'
    opt_marker_amber_chevron = 'A small amber chevron, the same size as everyone else''s, so it won''t cover them in a tandem.'
    opt_marker_purple_chevron = 'A small purple chevron, the same size as everyone else''s.'
    opt_marker_amber_car     = 'A little amber top-down sports car.'
    opt_marker_car_with_glow = 'The sports car with an amber underglow and headlight beams, always on.'
    opt_marker_car_glow_at_night = 'The sports car with an underglow; the headlight beams show only while your headlights are on.'
    opt_layout_full_navi     = 'Every extra: tag sparks, satellite, COMMS row, corner brackets, solid glass.'
    opt_layout_classic_compact = 'Matched GPS, COMMS and quick-chat rows with thin black edges and muted map art.'
    opt_layout_clean         = 'No sparks, satellite, COMMS row or brackets; thin frame; the map half see-through, players at full strength.'
    opt_layout_clean_solid_glass = 'Clean, with the map glass kept solid.'
    opt_layout_clean_clear_glass = 'Clean, with the map''s dark glass mostly see-through.'
    opt_layout_minimal       = 'Clean, and the GPS box goes too: only the tag and LINK / CHAT above the map.'
    opt_layout_clean_close_to_edges = 'Clean, with the map, radar, convoy list and speedo one grid line from the screen edges. (experimental)'
    opt_layout_clean_even_gaps = 'Clean, with every bottom corner two grid lines from the screen edges. (experimental)'
    opt_layout_clear_glass_close_to_edges = 'Clear glass and one grid line from the edges. (experimental)'
    opt_layout_minimal_close_to_edges = 'Bare, one grid line from the edges. (experimental)'
    opt_layout_tall_map      = 'Clean with a taller map (720 instead of 660), everything above it moves up. (experimental)'
    opt_layout_tall_map_close_to_edges = 'Tall, one grid line from the edges. (experimental)'
    opt_layout_tall_map_clear_glass = 'Tall with mostly see-through glass. (experimental)'
    opt_night_auto           = 'No glass by day, the dark glass while your headlights are on.'
    opt_night_dark_mode      = 'Our dark night glass behind the map, day and night.'
    opt_night_light_mode     = 'No glass behind the map, like the game''s own minimap.'
    opt_fx_no_effects        = 'No animated effects on the HUD.'
    opt_fx_sparks            = 'Small sparks and streaks around the minimap tag.'
    opt_event_vanilla_under_the_car = 'The event score box where the game puts it.'
    opt_event_top_left_column = 'A small event score box in the top-left corner.'
    opt_event_in_the_map_corner = 'A small event score box inside the minimap, bottom-right: clear of a long convoy list.'
    opt_looks_drift          = 'Trainer-style window: two coupes tandem drift a pixel sunset.'
    opt_looks_retro          = 'Night cruise through the neon city; click the scene for the desert and other versions.'
    opt_looks_nightdrive     = 'A rainy 3am run: out of the city, up a winding mountain road on headlights only, through a tunnel and over the bridge.'
    gui_fx               = 'HUD effects'
    gui_fx_tip           = 'Animated effects on the HUD: minimap, LINK button, skill score, speedo. Off turns them all off.'
    gui_fx_set           = 'FX set to {0}.'
    gui_fx_level         = 'Effect strength'
    gui_fx_level_tip     = 'How strong the HUD effects are, from barely there to full.'
    gui_fx_level_set     = 'FX intensity set to {0}%.'
    gui_event            = 'Event score box'
    gui_event_tip        = 'Where the score box for open drift, PR stunts and zones sits: the game''s spot right under your car, or small in the top-left column with the other scores.'
    gui_event_set        = 'Event score set to {0}.'
    gui_hud_options      = 'HUD options'
    gui_previews         = 'Previews'
    gui_previews_tip     = 'Show a screenshot of each mod when you hover it (where there is one). Click the mod''s name for a big view.'
    gui_preview_click    = 'Click the name for a bigger picture.'
}
$Text = $English.Clone()
$ModText = @{}   # mod folder name -> translated summary, beats mod.json's English one
$ModHint = @{}   # mod folder name -> translated hint (mod.json "hint": 'too dark? try X')
$Lang = Get-FH6Language -Config $cfg
$prevOutputEncoding = $null
if ($Lang -ne 'en') {
    $tr = Read-FH6LangFile $Lang
    if ($tr) {
        foreach ($p in $tr.PSObject.Properties) {
            if ($English.ContainsKey($p.Name) -and $p.Value -is [string] -and $p.Value) { $Text[$p.Name] = $p.Value }
        }
        if ($tr.mods) {
            foreach ($p in $tr.mods.PSObject.Properties) { if ($p.Value -is [string] -and $p.Value) { $ModText[$p.Name] = $p.Value } }
        }
        if ($tr.hints) {
            foreach ($p in $tr.hints.PSObject.Properties) { if ($p.Value -is [string] -and $p.Value) { $ModHint[$p.Name] = $p.Value } }
        }
    }
    # the console's OEM code page can't show CJK or Cyrillic; put it back on the way out
    try { $prevOutputEncoding = [Console]::OutputEncoding; [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false } catch { $prevOutputEncoding = $null }
}

# build number = the repo's commit count, same as the minimap tag; blank without Git (a downloaded zip)
function Get-Build {
    $root = Split-Path $PSScriptRoot -Parent
    if (-not (Test-Path -LiteralPath (Join-Path $root '.git'))) { return '' }
    try {
        $n = "$(& git -C $root rev-list --count HEAD 2>$null)".Trim()
        if ($n -match '^\d+$') { return $n }
    } catch { }
    ''
}
function L([string]$Key) {
    $s = $Text[$Key]
    if ($null -eq $s) { return $Key }
    if (-not $args.Count) { return $s }
    # a translation with a mangled {0} shouldn't take the menu down; English it is
    try { $s -f $args } catch { $English[$Key] -f $args }
}

function Get-TextWidth([string]$s) {
    # columns on screen: CJK, Hangul and full-width forms take two, so padding still lines up
    $w = 0
    foreach ($c in $s.ToCharArray()) {
        $n = [int]$c
        if (($n -ge 0x1100 -and $n -le 0x115F) -or ($n -ge 0x2E80 -and $n -le 0xA4CF) -or ($n -ge 0xAC00 -and $n -le 0xD7A3) -or
            ($n -ge 0xF900 -and $n -le 0xFAFF) -or ($n -ge 0xFE30 -and $n -le 0xFE4F) -or ($n -ge 0xFF00 -and $n -le 0xFF60) -or
            ($n -ge 0xFFE0 -and $n -le 0xFFE6)) { $w += 2 } else { $w++ }
    }
    $w
}
function Format-Pad([string]$s, [int]$Width) { $s + (' ' * [Math]::Max(0, $Width - (Get-TextWidth $s))) }
function Format-Rule([string]$Title) { $s = "  -- $Title "; $s + ('-' * [Math]::Max(0, 64 - (Get-TextWidth $s))) }
function Get-IssueText([string]$Issue) { if ($Text.ContainsKey("issue_$Issue")) { L "issue_$Issue" } else { $Issue } }
# status labels and plan verbs get padded to the longest one in the current language
$labelWidth = [int]('label_installed', 'label_update', 'label_broken', 'label_available' | ForEach-Object { Get-TextWidth $Text[$_] } | Measure-Object -Maximum).Maximum
$planWidth = [int]('plan_remove', 'plan_switch', 'plan_install', 'plan_reinstall' | ForEach-Object { Get-TextWidth $Text[$_] } | Measure-Object -Maximum).Maximum + 1
# same for the per-file issue words on the update/reinstall screens (never narrower than English's 8)
$issueWidth = [Math]::Max(8, [int]('issue_missing', 'issue_changed', 'issue_updated', 'issue_new', 'issue_removed' | ForEach-Object { Get-TextWidth $Text[$_] } | Measure-Object -Maximum).Maximum)

$TitleOf = @{}   # folder name -> menu title, filled by Get-ModList
# -Progress (the windows pass it): '@@progress n/total' on stdout while a job runs, so the window can fill a bar.
# Only where $script:ProgressOn says so (the first mod scan of -ListJson, and the steps of an apply / fix / remove all).
$script:ProgressOn = $false
function Send-Progress([int]$Done, [int]$Total) {
    if ($Progress -and $script:ProgressOn -and $Total -gt 0) { [Console]::Out.WriteLine("@@progress $Done/$Total"); [Console]::Out.Flush() }
}
# and what's going on, in words, for the busy screen: '@@hint <why this takes a while>', '@@status <the step right now>'
function Send-Line([string]$Kind, [string]$Line) {
    if ($Progress -and $script:ProgressOn) { [Console]::Out.WriteLine("@@$Kind " + ($Line -replace '\s+', ' ')); [Console]::Out.Flush() }
}

function Get-ModList {
    $records = @{}
    foreach ($r in Get-InstallRecords $cfg) { $records[$r.ModName] = $r }
    $dirs = @(Get-ChildItem -LiteralPath $ModsPath -Directory | Where-Object {
        # nothing deployable yet (just README/mod.json) means a mod still in the works; don't list it
        $records.ContainsKey($_.Name) -or
        @(Get-ModFiles $_.FullName).Count -gt 0
    })
    foreach ($name in $records.Keys) {
        if ($name -notin $dirs.Name) {
            $dirs += [pscustomobject]@{ Name = $name; FullName = (Join-Path $ModsPath $name) }
        }
    }
    $script:ScanDone = 0
    $list = @($dirs | ForEach-Object {
        $script:ScanDone++; Send-Progress $script:ScanDone $dirs.Count
        Send-Line 'status' (L 'status_check' ($_.Name -replace '^VCCC-', '') $script:ScanDone $dirs.Count)
        # mods\<Name>\mod.json, every key optional:
        #   "order": 10              install order, lower first (also picks the menu section)
        #   "variantOf": "OtherMod"  another version of OtherMod. Only one of a group can be installed
        #                            (they share files), "A" skips variants, and picking one while
        #                            its sibling is installed offers to switch.
        #   "optIn": true            "A" never installs it (third-party or experimental); pick it by number
        #   "experimental": true     not confirmed in game yet: own section at the end (or a tag on an
        #                            option), and "A" / profile "*" skip it like optIn
        #   "retired": true          out of the installer: hidden once uninstalled, and while still
        #                            installed it can only be removed or switched away from, never
        #                            updated or reinstalled
        $order = 1000
        $variantOf = $null
        $optIn = $false
        $experimental = $false
        $sourceMissing = -not (Test-Path -LiteralPath $_.FullName -PathType Container)
        $retired = $sourceMissing
        $meta = Join-Path $_.FullName 'mod.json'
        $j = $null
        if (Test-Path -LiteralPath $meta) {
            try {
                $j = Get-Content -LiteralPath $meta -Raw | ConvertFrom-Json
                if ($null -ne $j.order) { $order = [int]$j.order }
                if ($j.variantOf) { $variantOf = [string]$j.variantOf }
                if ($j.optIn) { $optIn = [bool]$j.optIn }
                if ($j.experimental) { $experimental = [bool]$j.experimental }
                if ($j.retired) { $retired = [bool]$j.retired }
            } catch { }
        }
        # menu blurb: mod.json "summary" if there is one, else the README's first line that isn't a heading
        $desc = if ($j -and $j.summary) { [string]$j.summary } else { '' }
        $readme = Join-Path $_.FullName 'README.md'
        if (-not $desc -and (Test-Path -LiteralPath $readme)) {
            $desc = Get-Content -LiteralPath $readme -Encoding UTF8 | Where-Object { $_.Trim() -and $_ -notmatch '^#' } | Select-Object -First 1
        }
        # what the menu calls it: mod.json "title" if set (the folder name is what installs are keyed by)
        $title = if ($j -and $j.title) { [string]$j.title } else { $_.Name }
        # a translated blurb from scripts\lang wins (reword mod.json's summary? update the JSONs too)
        if ($ModText.ContainsKey($_.Name)) { $desc = $ModText[$_.Name] }
        # optional pointer to a sibling option ("too dark? try ..."), mod.json "hint", translated in scripts\lang hints
        $hint = if ($ModHint.ContainsKey($_.Name)) { $ModHint[$_.Name] } elseif ($j -and $j.hint) { [string]$j.hint } else { '' }
        $rec = $records[$_.Name]
        if ($retired -and -not $rec) { return }
        $health = if ($rec) { Get-ModHealth $cfg $rec } else { $null }
        $state = if (-not $rec) { 'available' } elseif ($health.Ok) { 'installed' } else { 'broken' }
        [pscustomobject]@{
            Order       = $order
            Name        = $_.Name
            Title       = $title
            VariantOf   = $variantOf
            OptIn       = $optIn
            Experimental = $experimental
            Retired     = $retired
            Group       = $(if ($variantOf) { $variantOf } else { $_.Name })
            # window installer section (mod.json "category" on the base mod; variants follow their base)
            Category    = $(if ($j -and $j.category) { [string]$j.category } else { '' })
            Path        = $_.FullName
            State       = $state
            Problems    = $(if ($health) { $health.Problems } else { @() })
            UpdateOnly  = $(if ($health) { [bool]$health.UpdateOnly } else { $false })
            Description = $desc
            Hint        = $hint
            # longer hover text for the window (mod.json "details"); English for now
            Details     = $(if ($j -and $j.details) { [string]$j.details } else { '' })
            # the window's dropdown label for a base mod (mod.json "optionLabel", e.g. 'Silent'); default 'Standard'
            OptionLabel = $(if ($j -and $j.optionLabel) { [string]$j.optionLabel } else { '' })
            # judged on what actually gets deployed, hidden files skipped exactly as Deploy-Mod skips them
            HasDll      = if ($sourceMissing) { [bool]($rec.Files | Where-Object { $_.RelPath -match '\.(dll|asi|exe)$' }) }
                          else { [bool](Get-ModFiles $_.FullName | Where-Object { $_.Extension -in '.dll', '.asi', '.exe' }) }
        }
    } | Sort-Object Order, Name)
    foreach ($m in $list) { $script:TitleOf[$m.Name] = $m.Title }
    $list
}
function Get-Title([string]$Name) { if ($script:TitleOf.ContainsKey($Name)) { $script:TitleOf[$Name] } else { $Name } }

function Confirm-YesNo([string]$Question) {
    $a = Read-Host "$Question [y/N]"
    return ($a -match '^(y|yes)$')
}

function Show-Preview($mod, [switch]$Reinstall) {
    Write-Host (L 'preview_header')
    $extra = @{}
    if ($Reinstall) { $extra.Reinstall = $true }
    & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $mod.Path -WhatIf @extra @cfgArgs 2>&1 |
        ForEach-Object { "$_" } | Where-Object { $_ -notmatch 'Create Directory' } |
        ForEach-Object { '  ' + ($_ -replace '^What if: Performing the operation ', '') }
}

function Install-One($mod, [switch]$Yes) {
    Write-Host ''
    Write-Host (L 'hdr_install' $mod.Title) -ForegroundColor Cyan
    $blockers = @(Get-Blockers $mod '')
    if ($blockers) { $blockers = @(Resolve-RetiredBlockers $mod $blockers '' -Yes:$Yes) }
    if ($blockers) { Show-Blockers $mod $blockers; return }
    Update-AllBakes $mod
    if (-not $Yes) {
        Show-Preview $mod
        if (-not (Confirm-YesNo (L 'ask_install' $mod.Title))) { Write-Host (L 'skipped'); return }
    }
    & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $mod.Path @cfgArgs | ForEach-Object { "  $_" }
    if ($mod.Group -eq 'SilentStartMenu') { Sync-NowPlaying }
}

function Reinstall-One($mod, [switch]$Yes) {
    Write-Host ''
    # a new build can add a file another installed mod owns; say so plainly, the menu never uses -Force
    $blockers = @(Get-Blockers $mod '')
    if ($blockers) { $blockers = @(Resolve-RetiredBlockers $mod $blockers '' -Yes:$Yes) }
    if ($blockers) { Write-Host (L 'hdr_reinstall' $mod.Title) -ForegroundColor Cyan; Show-Blockers $mod $blockers; return }
    if ($mod.UpdateOnly) {
        Write-Host (L 'hdr_update' $mod.Title) -ForegroundColor Cyan
        Write-Host (L 'update_ready')
        foreach ($p in $mod.Problems) { Write-Host ('  ' + (Format-Pad (Get-IssueText $p.Issue) $issueWidth) + ' ' + $p.RelPath) -ForegroundColor Cyan }
        Write-Host (L 'update_keeps')
        if ($mod.Problems | Where-Object Issue -eq 'removed') { Write-Host (L 'update_dropped') }
    } else {
        Write-Host (L 'hdr_reinstall' $mod.Title) -ForegroundColor Cyan
        Write-Host (L 'reinstall_why')
        foreach ($p in $mod.Problems) { Write-Host ('  ' + (Format-Pad (Get-IssueText $p.Issue) $issueWidth) + ' ' + $p.RelPath) -ForegroundColor Yellow }
        Write-Host (L 'reinstall_note')
    }
    Update-AllBakes $mod
    if (-not $Yes) {
        Show-Preview $mod -Reinstall
        if (-not (Confirm-YesNo (L 'ask_reinstall' $mod.Title))) { Write-Host (L 'skipped'); return }
    }
    & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $mod.Path -Reinstall @cfgArgs | ForEach-Object { "  $_" }
}

function Get-InstalledSibling($mod, $mods) {
    # another version of the same mod (base or variant) that is installed, if any
    $mods | Where-Object { $_.Group -eq $mod.Group -and $_.Name -ne $mod.Name -and $_.State -ne 'available' } | Select-Object -First 1
}

function Get-Blockers($mod, [string]$ignore) {
    # files $mod would deploy that another installed mod (other than $ignore) already owns
    $owned = @{}
    foreach ($r in Get-InstallRecords $cfg) {
        if ($r.ModName -in $mod.Name, $ignore) { continue }
        foreach ($f in $r.Files) { $owned[$f.RelPath] = $r.ModName }
    }
    foreach ($f in Get-ModFiles $mod.Path) {
        $rel = Get-RelativePath $mod.Path $f.FullName
        if ($owned.ContainsKey($rel)) { [pscustomobject]@{ RelPath = $rel; Owner = $owned[$rel] } }
    }
}

function Show-Blockers($mod, $blockers) {
    $script:Trouble = $true
    $owners = @($blockers | Select-Object -ExpandProperty Owner | Sort-Object -Unique | ForEach-Object { Get-Title $_ })
    Write-Host (L 'blockers_head' $mod.Title ($owners -join ', ')) -ForegroundColor Yellow
    foreach ($b in $blockers) { Write-Host ("  {0}  ({1})" -f $b.RelPath, (Get-Title $b.Owner)) -ForegroundColor Yellow }
    # an owner whose own mod folder no longer ships the file just needs updating (F), not removing
    $stale = @($blockers | Where-Object { -not (Test-Path -LiteralPath (Join-Path (Join-Path $ModsPath $_.Owner) $_.RelPath)) })
    if ($stale.Count -eq @($blockers).Count) { Write-Host (L 'blockers_update' ($owners -join ', ')) -ForegroundColor Yellow }
    else { Write-Host (L 'blockers_fix' ($owners -join ', ')) -ForegroundColor Yellow }
}

function Test-Retired([string]$Name) {
    $meta = Join-Path (Join-Path $ModsPath $Name) 'mod.json'
    if (-not (Test-Path -LiteralPath $meta)) { return $false }
    try { [bool](Get-Content -LiteralPath $meta -Raw | ConvertFrom-Json).retired } catch { $false }
}

function Resolve-RetiredBlockers($mod, $blockers, [string]$ignore, [switch]$Yes) {
    # A retired mod still sitting on files the new build ships (Car Arrow's arrow went into the
    # Minimap) just steps aside, it's out of the installer anyway. Only when everything in the way
    # is retired: a live mod in the way is a real conflict and nothing gets touched.
    $owners = @($blockers | Select-Object -ExpandProperty Owner | Sort-Object -Unique)
    if (-not $owners.Count -or @($owners | Where-Object { -not (Test-Retired $_) }).Count) { return $blockers }
    foreach ($o in $owners) {
        Write-Host (L 'retired_steps_aside' (Get-Title $o) $mod.Title) -ForegroundColor Cyan
        if (-not $Yes -and -not (Confirm-YesNo (L 'ask_remove' (Get-Title $o)))) { Write-Host (L 'skipped'); return $blockers }
        # Write-Host, not output: anything this function outputs counts as a leftover blocker
        & "$PSScriptRoot\Restore-Vanilla.ps1" -ModName $o @cfgArgs | ForEach-Object { Write-Host "  $_" }
    }
    @(Get-Blockers $mod $ignore)
}

function Switch-One($from, $to, [switch]$Yes) {
    Write-Host ''
    Write-Host (L 'hdr_switch' $from.Title $to.Title) -ForegroundColor Cyan
    if ($to.Description) { Write-Host "  $($to.Description)" -ForegroundColor DarkGray }
    # Run every check Deploy-Mod could refuse on before removing anything, or a refused install
    # leaves you with neither version. Overlaps with other installed mods first, then the rest
    # (nothing to deploy, Xbox package files, zips without the game's layout).
    $blockers = @(Get-Blockers $to $from.Name)
    if ($blockers) { $blockers = @(Resolve-RetiredBlockers $to $blockers $from.Name -Yes:$Yes) }
    if ($blockers) { Show-Blockers $to $blockers; return }
    Update-AllBakes $to
    try { Assert-ModDeployable $cfg $to.Path }
    catch { $script:Trouble = $true; Write-Host (L 'switch_cant' $to.Title $_.Exception.Message) -ForegroundColor Yellow; Write-Host (L 'switch_kept' $from.Title) -ForegroundColor Yellow; return }
    Write-Host (L 'switch_explain' $from.Title $to.Title)
    if (-not $Yes -and -not (Confirm-YesNo (L 'ask_switch' $to.Title))) { Write-Host (L 'skipped'); return }
    try {
        & "$PSScriptRoot\Restore-Vanilla.ps1" -ModName $from.Name @cfgArgs | ForEach-Object { "  $_" }
    } catch {
        Write-Host (L 'switch_not_removed' $from.Title $to.Title) -ForegroundColor Yellow
        throw
    }
    # Deploy-Mod's up-front checks all passed above, so a failure here means someone started the
    # game in between or the disk hiccuped. Don't put $from back automatically: after a part-way
    # copy that could back up some of $to's files as if they were the game's originals.
    try {
        & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $to.Path @cfgArgs | ForEach-Object { "  $_" }
        if ($to.Group -eq 'SilentStartMenu') { Sync-NowPlaying }
    } catch {
        $script:Trouble = $true; Write-Host (L 'switch_failed' $to.Title $_.Exception.Message) -ForegroundColor Red
        Write-Host (L 'switch_recover' $from.Title $to.Title) -ForegroundColor Yellow
    }
}

function Remove-One($mod) {
    Write-Host ''
    Write-Host (L 'hdr_remove' $mod.Title) -ForegroundColor Cyan
    if (-not (Confirm-YesNo (L 'ask_remove' $mod.Title))) { Write-Host (L 'skipped'); return }
    & "$PSScriptRoot\Restore-Vanilla.ps1" -ModName $mod.Name @cfgArgs | ForEach-Object { "  $_" }
    if ($mod.Group -eq 'SilentStartMenu') { Sync-NowPlaying }
}

# ---- profiles: whole loadouts in one go, defined in mods\profiles.json ----
function Get-Profiles {
    $f = Join-Path $ModsPath 'profiles.json'
    $names = @{}
    if (Test-Path -LiteralPath $f) {
        try {
            foreach ($profile in (Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).profiles) {
                if ($profile.name) { $names[$profile.name] = $true; $profile }
            }
        }
        catch { Write-Host (L 'profiles_bad' $_.Exception.Message) -ForegroundColor Yellow }
    }
    $localProfiles = Join-Path $cfg.BackupRoot 'profiles'
    foreach ($file in (Get-ChildItem -LiteralPath $localProfiles -Filter '*.json' -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime, Name)) {
        try {
            $profile = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($profile.name -and $profile.exact -eq $true -and $profile.mods -is [array] -and -not $names.ContainsKey($profile.name)) {
                $names[$profile.name] = $true
                $profile
            }
        }
        catch { Write-Host (L 'profiles_bad' $_.Exception.Message) -ForegroundColor Yellow }
    }
}

function Get-ProfileDesired($prof, $mods) {
    # group -> the one mod of it the profile wants. A selection from the window installer sets
    # "exact": true, so naming a base means the base (no keeping another installed version).
    $names = @($prof.mods | ForEach-Object { [string]$_ })
    $except = @($prof.except | ForEach-Object { [string]$_ })
    $usable = @($mods | Where-Object { -not $_.Retired })
    $wanted = @($usable | Where-Object {
        ($names -contains $_.Name -or ($names -contains '*' -and -not $_.VariantOf -and -not $_.OptIn -and -not $_.Experimental)) -and
        $except -notcontains $_.Name -and -not ($except -contains '@dll' -and $_.HasDll)
    })
    $desired = @{}
    foreach ($w in $wanted) {
        # a named variant beats its base
        if (-not $desired.ContainsKey($w.Group) -or $w.VariantOf) { $desired[$w.Group] = $w }
    }
    if ($prof.exact) { return $desired }
    foreach ($g in @($desired.Keys)) {
        $d = $desired[$g]
        if ($d.VariantOf) { continue }
        # profile only names the base: keep whichever other version you already run (NorthUp, Dim...)
        $have = $usable | Where-Object { $_.Group -eq $g -and $_.Name -ne $d.Name -and $_.State -ne 'available' } | Select-Object -First 1
        # ...except in known-good: an experimental version isn't known good, so K goes back to the base
        if ($have -and -not ($prof.name -eq 'known-good' -and $have.Experimental)) { $desired[$g] = $have }
    }
    $desired
}

function Get-ProfilePlan($prof, $mods) {
    # What applying $prof would do: Remove (installed, not wanted), Switch (another version of a
    # wanted mod is installed), Install (wanted, not there), Reinstall (wanted, but the game undid
    # it or a newer build is waiting). Retired mods never count as wanted.
    # "mods": ["*"] means every regular mod (no variants, no opt-ins). "except" knocks names back
    # out, and "@dll" in it drops anything carrying a DLL, which is what an online profile wants.
    $names = @($prof.mods | ForEach-Object { [string]$_ })
    $usable = @($mods | Where-Object { -not $_.Retired })
    $unknown = @($names | Where-Object { $_ -ne '*' -and -not ($usable | Where-Object Name -eq $_) })
    $desired = Get-ProfileDesired $prof $mods
    if ($prof.exact) {
        foreach ($retired in $mods | Where-Object { $_.Retired -and $_.State -ne 'available' -and $_.Name -in $names }) {
            if (-not $desired.ContainsKey($retired.Group)) { $desired[$retired.Group] = $retired }
        }
    }
    $plan = [pscustomobject]@{ Remove = @(); Switch = @(); Install = @(); Reinstall = @(); Unknown = $unknown }
    foreach ($m in $mods | Where-Object { $_.State -ne 'available' }) {
        $d = $desired[$m.Group]
        if (-not $d) { $plan.Remove += $m }
        elseif ($d.Name -ne $m.Name) { $plan.Switch += [pscustomobject]@{ From = $m; To = $d } }
    }
    foreach ($d in $desired.Values | Sort-Object Order, Name) {
        if ($d.Retired) { continue }
        if ($plan.Switch | Where-Object { $_.To.Name -eq $d.Name }) { continue }
        if ($d.State -eq 'available') { $plan.Install += $d }
        elseif ($d.State -eq 'broken') { $plan.Reinstall += $d }
    }
    $plan
}

function Assert-Selection($profile, $mods) {
    if ($profile.mods -isnot [array]) { throw 'The selection must contain a mods array.' }
    $names = @($profile.mods)
    $selected = @($mods | Where-Object { $_.Name -in $names })
    $unknown = @($names | Where-Object { $_ -notin $selected.Name })
    if ($unknown.Count) { throw "Selection contains unavailable mods: $($unknown -join ', '). Refresh the list and try again." }
    $variants = @($selected | Group-Object Group | Where-Object Count -gt 1)
    if ($variants.Count) { throw "Choose only one version of each mod: $($variants.Name -join ', ')." }

    $owned = @{}
    foreach ($mod in $selected) {
        if ($mod.Retired) { continue }
        foreach ($file in Get-ModFiles $mod.Path) {
            $relative = Get-RelativePath $mod.Path $file.FullName
            $key = Get-LogicalPath $relative
            $owner = $owned[$key]
            if ($owner -and $owner.Name -ne $mod.Name) {
                throw "The selection conflicts: $($owner.Title) and $($mod.Title) both provide $key. Choose one and try again."
            }
            $owned[$key] = $mod
        }
    }
}

function Test-PlanEmpty($plan) {
    -not ($plan.Remove.Count + $plan.Switch.Count + $plan.Install.Count + $plan.Reinstall.Count)
}

function Show-Plan($plan) {
    # verbs padded to the longest one, so the names line up in any language
    foreach ($m in $plan.Remove) { Write-Host ('  - ' + (Format-Pad (L 'plan_remove') $planWidth) + $m.Title) -ForegroundColor Yellow }
    foreach ($s in $plan.Switch) { Write-Host ('  ~ ' + (Format-Pad (L 'plan_switch') $planWidth) + "$($s.From.Title) -> $($s.To.Title)") -ForegroundColor Cyan }
    foreach ($m in $plan.Install) { Write-Host ('  + ' + (Format-Pad (L 'plan_install') $planWidth) + $m.Title) -ForegroundColor Green }
    foreach ($m in $plan.Reinstall) { Write-Host ('  * ' + (Format-Pad (L 'plan_reinstall') $planWidth) + $m.Title) -ForegroundColor Cyan }
    foreach ($n in $plan.Unknown) { Write-Host ('  ? ' + (L 'plan_unknown' $n)) -ForegroundColor DarkYellow }
}

function Invoke-Profile($prof, $mods, [switch]$Yes) {
    Write-Host ''
    Write-Host (L 'hdr_profile' $prof.name) -ForegroundColor Cyan
    if ($prof.summary) { Write-Host "  $($prof.summary)" -ForegroundColor DarkGray }
    $plan = Get-ProfilePlan $prof $mods
    if (Test-PlanEmpty $plan) { Show-Plan $plan; Write-Host ('  ' + (L 'plan_nothing')) -ForegroundColor Green; return }
    Show-Plan $plan
    if (Get-Process -Name $cfg.GameProcess -ErrorAction SilentlyContinue) { $script:Trouble = $true; Write-Host (L 'close_game_first') -ForegroundColor Yellow; return }
    if (-not $Yes -and -not (Confirm-YesNo (L 'ask_profile' $prof.name))) { Write-Host (L 'skipped'); return }
    # the window's bar: one tick per step of the first pass
    $steps = @($plan.Remove).Count + @($plan.Switch).Count + @($plan.Reinstall).Count + @($plan.Install).Count
    $script:StepsDone = 0; $script:ProgressOn = $true
    $tick = { if ($script:StepsDone -lt $steps) { $script:StepsDone++; Send-Progress $script:StepsDone $steps } }
    # One pass can leave something blocked by a step that only ran after it (a switch needing a
    # file a later update frees), so go again while each pass still gets somewhere. Max 3 passes.
    for ($pass = 0; $pass -lt 3; $pass++) {
        # removals first, so installs never trip over files a removed mod still owns
        foreach ($m in $plan.Remove) {
            Write-Host ''; Write-Host (L 'hdr_remove' $m.Title) -ForegroundColor Cyan
            Send-Line 'status' (L 'status_remove' $m.Title)
            Invoke-Safely { & "$PSScriptRoot\Restore-Vanilla.ps1" -ModName $m.Name @cfgArgs | ForEach-Object { "  $_" } }
            & $tick
        }
        foreach ($s in $plan.Switch) { Send-Line 'status' (L 'status_switch' $s.From.Title $s.To.Title); Invoke-Safely { Switch-One $s.From $s.To -Yes }; & $tick }
        # updates before new installs: an updated mod can drop a file a new one takes over (the speedo left DarkMode)
        foreach ($m in $plan.Reinstall) { Send-Line 'status' (L 'status_update' $m.Title); Invoke-Safely { Reinstall-One $m -Yes }; & $tick }
        foreach ($m in $plan.Install) { Send-Line 'status' (L 'status_install' $m.Title); Invoke-Safely { Install-One $m -Yes }; & $tick }
        $script:ProgressOn = $false   # later passes (rare) don't move the bar
        $before = ($plan | ConvertTo-Json -Depth 4 -Compress)
        $plan = Get-ProfilePlan $prof @(Get-ModList)
        if ((Test-PlanEmpty $plan) -or ($plan | ConvertTo-Json -Depth 4 -Compress) -eq $before) { break }
    }
    Sync-NowPlaying
    $left = Get-ProfilePlan $prof @(Get-ModList)
    if (Test-PlanEmpty $left) { Write-Host ''; Write-Host (L 'profile_done' $prof.name) -ForegroundColor Green }
    else { $script:Trouble = $true; Write-Host ''; Write-Host (L 'profile_left') -ForegroundColor Yellow; Show-Plan $left }
}

function Select-Profile($mods, [string]$Pick) {
    # $Pick = "3" / "3!" from a main-menu "P3" / "P3!": straight to that profile, no list
    $profiles = @(Get-Profiles)
    if (-not $profiles) { Write-Host (L 'no_profiles') -ForegroundColor Yellow; return }
    if ($Pick -match '^(\d+)(!?)$') {
        $n = [int]$Matches[1]
        if ($n -lt 1 -or $n -gt $profiles.Count) { Write-Host (L 'no_such_profile') -ForegroundColor Yellow; return }
        Invoke-Profile $profiles[$n - 1] $mods -Yes:($Matches[2] -eq '!'); return
    }
    Write-Host ''
    Write-Host (Format-Rule (L 'profiles_title')) -ForegroundColor DarkCyan
    for ($i = 0; $i -lt $profiles.Count; $i++) {
        $p = $profiles[$i]
        $now = if (Test-PlanEmpty (Get-ProfilePlan $p $mods)) { '   <- ' + (L 'profile_current') } else { '' }
        Write-Host (' {0,2}) {1}{2}' -f ($i + 1), $p.name, $now) -ForegroundColor $(if ($now) { 'Green' } else { 'Gray' })
        if ($p.summary) { Write-Host "       $($p.summary)" -ForegroundColor DarkGray }
    }
    $a = "$(Read-Host (L 'prompt_profile'))".Trim()
    if ($a -notmatch '^(\d+)(!?)$') { return }
    $n = [int]$Matches[1]
    if ($n -lt 1 -or $n -gt $profiles.Count) { Write-Host (L 'no_such_profile') -ForegroundColor Yellow; return }
    Invoke-Profile $profiles[$n - 1] $mods -Yes:($Matches[2] -eq '!')
}

# ---- loading theme (T): which of the six themed loading videos normal loads play ----
# The game only shuffles its loading videos on season changes; normal loads always use the
# one our Loading.xaml names. T steps to the next theme, rebuilds that one small XAML and,
# if LoadingScreens is installed, swaps just that file in. The choice lives in the mod's
# mod.json ("theme"), which never gets deployed.
$repoRoot = Split-Path $PSScriptRoot -Parent
# Loading.xaml carries the theme and the tips, baked in the menu's language. Rebuilt on T and
# right before LoadingScreens goes in, so a German PC gets German tips (English comes out
# byte-identical to the committed file). Only for the repo's own mods folder.
function Update-LoadingXaml {
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repoRoot 'tools\make_loadingscreens_xaml.ps1') -Lang $Lang | Out-Null
    if ($LASTEXITCODE) { Write-Host (L 'tips_failed') -ForegroundColor Yellow; return $false }
    $true
}
# Now Playing card (VCCC-StartScreenVideo-NowPlaying): the start screen file gets the installed menu song's
# "Artist - Title" baked in right before it goes in, and again whenever the song changes. No song (or a title
# without " - ") gives the plain start screen.
$NowPlayingMod = 'VCCC-StartScreenVideo-NowPlaying'
function Get-MenuSongTitle {
    $rec = Get-InstallRecords $cfg | Where-Object { $_.ModName -like 'VCCC-MenuMusic-*' } | Select-Object -First 1
    if (-not $rec) { return '' }
    $meta = Join-Path (Join-Path $ModsPath $rec.ModName) 'mod.json'
    try { $title = [string](Get-Content -LiteralPath $meta -Raw -Encoding UTF8 | ConvertFrom-Json).title } catch { return '' }
    if ($title -like '* - *') { $title } else { '' }
}
function Sync-NowPlayingVideos($mod) {
    # the card version replaces StartScreenVideo, so it has to bring the welcome video along (otherwise the stock
    # start video comes back). Hard links when possible, so the 750 MB doesn't sit on disk twice.
    $src = Join-Path (Join-Path $ModsPath 'VCCC-StartScreenVideo') 'mediapc\UI\videos'
    if (-not (Test-Path -LiteralPath $src)) { return }
    foreach ($f in Get-ChildItem -LiteralPath $src -Recurse -File -Filter *.bk2) {
        $dst = Join-Path (Join-Path $mod.Path 'mediapc\UI\videos') $f.FullName.Substring($src.Length + 1)
        $have = Get-Item -LiteralPath $dst -ErrorAction SilentlyContinue
        if ($have -and $have.Length -eq $f.Length -and $have.LastWriteTimeUtc -eq $f.LastWriteTimeUtc) { continue }
        New-Item -ItemType Directory -Force -Path (Split-Path $dst) | Out-Null
        if ($have) { Remove-Item -LiteralPath $dst -Force }
        try { New-Item -ItemType HardLink -Path $dst -Target $f.FullName -ErrorAction Stop | Out-Null }
        catch { Copy-Item -LiteralPath $f.FullName -Destination $dst -Force }
    }
}
# Runs one of the bake tools; a missing Python or a failed bake is reported and counts as trouble (CHECK THE LOG).
function Invoke-PyBake([string]$What, [object[]]$ArgList) {
    $python = Get-PythonPath
    if (-not $python) { $script:Trouble = $true; Write-Host (L 'python_missing' $What) -ForegroundColor Yellow; return $false }
    $prev = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    $o = @(& $python -I @ArgList 2>&1)
    $code = $LASTEXITCODE
    $ErrorActionPreference = $prev
    if ($code) { $script:Trouble = $true; Write-Host (L 'bake_failed' $What ((@($o | ForEach-Object { "$_" }) | Select-Object -Last 3) -join ' ')) -ForegroundColor Yellow; return $false }
    $true
}
# Every per-PC setting baked in before a mod goes in (install, reinstall, switch, and the window's setting changes).
function Update-AllBakes($mod) {
    $previousTrouble = $script:Trouble
    $script:Trouble = $false
    try {
        Update-LoadingTips $mod
        Update-NowPlaying $mod
        Update-ScreenLayout $mod
        Update-MenuLogo $mod
        [void](Update-MinimapAngle $mod)
        Update-Fx $mod
        Update-EventScore $mod
        Update-ThemeLayout $mod
        [void](Update-UiScale $mod)
        [void](Update-Wheelspin $mod)
        [void](Update-TelemetryGlass $mod)
        if ($script:Trouble) { throw "Could not prepare $($mod.Title). Check the preceding messages." }
    } finally {
        $script:Trouble = $previousTrouble -or $script:Trouble
    }
}
function Update-NowPlaying($mod) {
    if ($mod.Name -ne $NowPlayingMod) { return }
    if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) { return }
    Sync-NowPlayingVideos $mod
    $out = Join-Path $mod.Path 'mediapc\UI\Scenes\Anthem\A_Splash.xaml'
    # no menu song (silent start screen) = the plain screen: an empty title would reach Python as a missing argument
    $song = [string](Get-MenuSongTitle)
    $np = if ($song.Trim()) { @('--now-playing', $song) } else { @() }
    [void](Invoke-PyBake 'the Now Playing card' (@((Join-Path $repoRoot 'tools\make_splash_xaml.py')) + $np + @('--out', $out)))
}
function Sync-NowPlaying {
    # after the menu song changed: the installed card follows it
    $np = Get-ModList | Where-Object { $_.Name -eq $NowPlayingMod -and $_.State -ne 'available' } | Select-Object -First 1
    if (-not $np) { return }
    Update-NowPlaying $np
    $np = Get-ModList | Where-Object { $_.Name -eq $NowPlayingMod } | Select-Object -First 1
    if ($np -and $np.State -eq 'broken') { Invoke-Safely { & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $np.Path -Reinstall @cfgArgs | ForEach-Object { "  $_" } } }
}
# Screen preset (the window's top dropdown). The HUD sizes itself by screen height, so only the screen's shape matters.
# Menu pages (telemetry) sit in a 1920x1080 box in the middle, and at UI scale 66% there's an empty band round it on
# every screen: the table is parked in the box's bottom-left corner and shifted left / down across that band (side,
# bottom; units) so it lands right on the minimap's spot (the HUD's hidden while telemetry is open). The side shift is
# the band minus 17.4: the HUD keeps a bit of extra room on the left, so that's where the map frame really is. Kept per
# PC in <BackupRoot>\screen.json, not in Git.
$Screens = [ordered]@{ '3840x1600' = '-984.2,286.4'; '16:9' = '-475.1,286.4' }   # 11-25: 2 up and over with the map   # Y +10.2 (11-25 capture: it sat ~10 px above the map)   # 1080p / 1440p / 4K all came out the same
# The pop-up banner (convoy joins, invites) flush in the minimap's bottom-right corner, mirroring the bottom-left: its right edge
# from the screen left, and its bottom, in HUD units (tools\make_convoy_toast.py). That page stretches like the HUD and the map
# is anchored bottom-left, so every screen gets the same spot; kept per screen so a measured nudge can go in.
$ToastPos = [ordered]@{ '3840x1600' = '212.625,856'; '16:9' = '212.625,856' }   # right above the map, the convoy list stacks up above it
# Car select stats card pushed out to the far left (tools\set_carselect_panel.py): X in page units per screen, so the
# card sits 60 from the screen edge (page box band at UI scale 66% + the card's own 76, minus 60). The page title and the
# make tabs carry the same shift line (tools\set_carselect_header.py), so they move with it.
$CarSelectX = [ordered]@{ '3840x1600' = '-1019.6'; '16:9' = '-510.5' }
# at another UI scale k the page box and its bands change size (the card isn't held, it grows with the game's setting):
# band = (HUD width at k=1 / k - 1920) / 2 page units, and the 60 gap shrinks with it so it stays the same size on screen
$ScreenWidthAt100 = [ordered]@{ '3840x1600' = 2592.0; '16:9' = 1920.0 }
function Get-CarSelectX {
    $s = Get-Screen
    $u = Get-UiScale
    if ($u -eq '66') { return $CarSelectX[$s] }
    $k = [double]$u / 100
    $band = ($ScreenWidthAt100[$s] / $k - 1920) / 2
    (-($band + 76 - 60 * 0.66 / $k)).ToString('0.0', [Globalization.CultureInfo]::InvariantCulture)
}
function Get-Screen {
    $f = Join-Path $cfg.BackupRoot 'screen.json'
    $s = ''
    try { $s = [string](Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).screen } catch { }
    if ($s -in '1080p', '1440p', '4K') { $s = '16:9' }   # the old separate 16:9 picks
    if ($Screens.Contains($s)) { return $s }
    # nothing picked yet: go by the main monitor's shape (a fresh install on a 1080p laptop got the ultrawide numbers)
    try {
        Add-Type -AssemblyName System.Windows.Forms
        $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
        if ($b.Height -gt 0 -and ($b.Width / $b.Height) -lt 2.0) { return '16:9' }
    } catch { }
    '3840x1600'
}
function Update-ScreenLayout($mod) {
    if ((Test-Theme $mod)) {
        $f = Join-Path $mod.Path 'mediapc\UI\Scenes\Anthem\A_Telemetry.xaml'
        $pat = '(<TranslateTransform X=")-?[\d.]+" Y="-?[\d.]+("/></Grid.RenderTransform> <!-- vibeLiNK telemetry: shift -->)'
        $xy = $Screens[(Get-Screen)] -split ','
        $val = $xy[0] + '" Y="' + $xy[1]
    } elseif ($mod.Name -eq 'VCCC-Minimap') {
        $f = Join-Path $mod.Path 'mediapc\UI\Scenes\Anthem\A_NotificationLayer.xaml'
        $pat = '(<!-- vibeLiNK toast:[^\r\n]*\r?\n\s*<Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" )Width="[\d.]+" Margin="0,0,0,[\d.]+"(>)'
        $xy = $ToastPos[(Get-Screen)] -split ','
        $val = 'Width="' + $xy[0] + '" Margin="0,0,0,' + $xy[1] + '"'
    } else { return }
    if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) { return }
    if (-not (Test-Path -LiteralPath $f)) { return }
    $bytes = [IO.File]::ReadAllBytes($f)
    $bom = $bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF
    $t = [IO.File]::ReadAllText($f)
    $new = [regex]::Replace($t, $pat, ('${1}' + $val + '${2}'))
    if ($new -ne $t) { [IO.File]::WriteAllText($f, $new, (New-Object Text.UTF8Encoding $bom)) }
    if ((Test-Theme $mod)) {
        $cf = Join-Path $mod.Path 'mediapc\UI\Scenes\Anthem\A_CarSelect.xaml'
        if (Test-Path -LiteralPath $cf) {
            $cb = [IO.File]::ReadAllBytes($cf)
            $cbom = $cb.Length -ge 3 -and $cb[0] -eq 0xEF -and $cb[1] -eq 0xBB -and $cb[2] -eq 0xBF
            $ct = [IO.File]::ReadAllText($cf)
            $cn = [regex]::Replace($ct, '(<TranslateTransform X=")-?[\d.]+("/></Grid.RenderTransform> <!-- vibeLiNK carselect: shift -->)', ('${1}' + (Get-CarSelectX) + '${2}'))
            if ($cn -ne $ct) { [IO.File]::WriteAllText($cf, $cn, (New-Object Text.UTF8Encoding $cbom)) }
        }
    }
}
# The menu logo (car select, tuning, Creative Hub, pause): its small line reads the loader's version and build, stamped
# into the theme right before it goes in (tools\make_menu_logos.py writes the line; no Git = no build number).
$MenuLogoPages = @('A_CarSelect', 'A_TuningOptions', 'A_UserContentShowroom', 'A_PauseMenu')
function Update-MenuLogo($mod) {
    if (-not (Test-Theme $mod)) { return }
    if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) { return }
    $verFile = Join-Path $repoRoot 'VERSION'
    $ver = if (Test-Path -LiteralPath $verFile) { "$(Get-Content -LiteralPath $verFile -TotalCount 1)".Trim() } else { '' }
    $bld = Get-Build
    $text = $(if ($ver -match '^[\w.]+$') { 'V' + $ver } else { '' }) + $(if ($bld) { " BUILD $bld" })
    foreach ($page in $MenuLogoPages) {
        $f = Join-Path $mod.Path "mediapc\UI\Scenes\Anthem\$page.xaml"
        if (-not (Test-Path -LiteralPath $f)) { continue }
        $bytes = [IO.File]::ReadAllBytes($f)
        $bom = $bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF
        $t = [IO.File]::ReadAllText($f)
        $new = [regex]::Replace($t, '(<local:FZTextBlock Text=")[^"]*("[^\r\n]*<!-- vibecheck logo: version -->)', ('${1}' + $text.Trim() + '${2}'))
        if ($new -ne $t) { [IO.File]::WriteAllText($f, $new, (New-Object Text.UTF8Encoding $bom)) }
    }
}
# Minimap angle (the window's second dropdown): baked into the minimap's UI.zip right before it goes in.
# Kept per PC in <BackupRoot>\angle.json. The value is the camera elevation in degrees. Google = 50 with the map
# picture faint under the game's crisp roads.
$Angles = [ordered]@{ 'Vanilla' = 60 }   # the game sets the minimap tilt itself (30 / 40 / 89 all looked the same in game), so just the game's own
$RoadsOnly = @('Vanilla')   # every angle keeps the map picture faint (see-through)
# Road width (next to the angle): tools\set_minimap_roads.py scales the HUD map's road lines; kept in <BackupRoot>\roads.json.
$RoadWidths = @('Stock', 'Snug', 'Balanced', 'Thin')
function Get-Roads {
    $f = Join-Path $cfg.BackupRoot 'roads.json'
    $r = ''
    try { $r = [string](Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).roads } catch { }
    if ($RoadWidths -contains $r) { $r } else { 'Stock' }
}
# Marker and map mode (next to the arrows): tools\set_minimap_marker.py / set_minimap_night.py bake them into the
# minimap's UI.zip like the angle; kept per PC in <BackupRoot>\marker.json / night.json.
$Markers = @('Vanilla', 'Chevron', 'Amber chevron', 'Car', 'Car glow', 'Car day/night')
function Get-Marker {
    $f = Join-Path $cfg.BackupRoot 'marker.json'
    $r = ''
    try { $r = [string](Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).marker } catch { }
    if ($Markers -contains $r) { $r } else { 'Chevron' }
}
# map mode: the glass behind the map. Dark / Light = always the night / day strength of the layout's glass, Auto = it
# follows your headlights (the old 'Map at night' On); the name -> what set_minimap_night.py takes
$NightModes = [ordered]@{ 'Auto' = 'auto'; 'Dark mode' = 'dark'; 'Light mode' = 'light' }
function Get-Night {
    $f = Join-Path $cfg.BackupRoot 'night.json'
    $r = ''
    try { $r = [string](Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).night } catch { }
    if ($r -eq 'On') { $r = 'Auto' } elseif ($r -eq 'Off') { $r = 'Dark mode' }   # saved by the old On/Off switch
    if ($r -and $NightModes.Contains($r)) { ($NightModes.Keys | Where-Object { $_ -eq $r } | Select-Object -First 1) } else { 'Dark mode' }
}
# Layout (next to the marker): tools\set_minimap_layout.py bakes it into the minimap's UI.zip; kept per PC in
# <BackupRoot>\layout.json. Runs after the night switch, which resets the glass the layout sets.
# the presets are the files in tools\layouts (one per pick, sorted by their "order"); the theme half moves the radar,
# convoy list and speedo to match
$Layouts = @(Get-ChildItem -LiteralPath (Join-Path $repoRoot 'tools\layouts') -Filter *.json -ErrorAction SilentlyContinue | ForEach-Object {
    $o = 999; try { $o = [int](Get-Content -LiteralPath $_.FullName -Raw | ConvertFrom-Json).order } catch { }
    [pscustomobject]@{ Name = $_.BaseName; Order = $o }
} | Sort-Object Order, Name | ForEach-Object { $_.Name })
if (-not $Layouts) { $Layouts = @('Standard') }
function Get-Layout {
    $f = Join-Path $cfg.BackupRoot 'layout.json'
    $r = ''
    try { $r = [string](Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).layout } catch { }
    if ($Layouts -contains $r) { $r } else { 'Standard' }
}
function Update-LegacyNight($mods) {
    # 'Map at night' saved On / Off (or nothing at all, which meant Off): name the pick in the map mode terms and re-bake the
    # staged minimap once, so it really is what the window shows (an installed minimap then shows as an update)
    $f = Join-Path $cfg.BackupRoot 'night.json'
    $raw = ''
    if (Test-Path -LiteralPath $f) { try { $raw = [string](Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).night } catch { } }
    if ($raw -and $raw -notin 'On', 'Off') { return }
    $mm = @($mods | Where-Object { $_.Name -eq 'VCCC-Minimap' })[0]
    if (-not $mm) { return }
    # only for this PC's own setup: a test config (-ConfigPath to a dummy) must never bake into the repo's staged mods
    if ($ConfigPath -and (Resolve-Path -LiteralPath $ConfigPath).Path -ne (Join-Path $repoRoot 'fh6.config.psd1')) { return }
    if (-not (Get-PythonPath)) { return }   # nothing can bake; Get-Night already reads the old value right
    $before = if (Test-Path -LiteralPath $f) { [IO.File]::ReadAllText($f) } else { $null }
    [IO.File]::WriteAllText($f, ([ordered]@{ night = (Get-Night) } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
    $was = $script:Trouble
    $r = Update-MinimapAngle $mm
    $script:Trouble = $was   # a failed migration mustn't flag the job it runs in front of; the next install reports it
    if ($r -and -not $r.Night) {
        # the bake didn't go in: keep the old value so it's tried again next time
        if ($null -ne $before) { [IO.File]::WriteAllText($f, $before, (New-Object Text.UTF8Encoding $false)) } else { Remove-Item -LiteralPath $f -ErrorAction SilentlyContinue }
    }
}
# Compass strip (experimental): tools\set_minimap_compass.py shows it and places it for the layout and screen picks;
# kept per PC in <BackupRoot>\compass.json
$CompassModes = @('Off', 'On', 'Bars')   # Bars = on, people as thick bars (test)
function Get-ScreenAspect {
    # the main monitor's own pixel shape when it's the same kind of screen as the Screen pick (wider than 2:1 = the
    # ultrawide pick), so the compass centres right on 16:10, 2560x1080 and the like; '' = go by the pick
    try {
        Add-Type -AssemblyName System.Windows.Forms
        $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
        if ($b.Width -le 0 -or $b.Height -le 0) { return '' }
        if ((($b.Width / $b.Height) -ge 2.0) -ne ((Get-Screen) -eq '3840x1600')) { return '' }
        "$($b.Width):$($b.Height)"
    } catch { '' }
}
# Player arrow size (test): tools\set_minimap_arrow_size.py; kept per PC in <BackupRoot>\arrowsize.json (internal name)
$ArrowSizes = @('normal', 'large')
function Get-ArrowSize {
    $f = Join-Path $cfg.BackupRoot 'arrowsize.json'
    $r = ''
    try { $r = [string](Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).arrowSize } catch { }
    if ($ArrowSizes -contains $r) { $r.ToLower() } else { 'normal' }
}
# Wheelspins: tools\set_wheelspin.py bakes vanilla / quick timings into the theme's wheelspin pages; kept per PC in
# <BackupRoot>\wheelspin.json (internal name)
$Wheelspins = @('vanilla', 'quick')
function Get-Wheelspin {
    $f = Join-Path $cfg.BackupRoot 'wheelspin.json'
    $r = ''
    try { $r = [string](Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).wheelspin } catch { }
    if ($Wheelspins -contains $r) { $r.ToLower() } else { 'vanilla' }
}
# Telemetry glass = the map glass (tools\set_telemetry_glass.py): Dark mode and Auto = the layout's dark glass, Light = none
$GlassNight = @{ solid = 'F2'; half = 'CC'; clear = '99'; smoke = 'B8' }
function Get-TelemetryAlpha {
    if ($NightModes[(Get-Night)] -eq 'light') { return '00' }   # Auto: the map's dark glass (the page can't see the headlights)
    $g = 'solid'
    try { $g = [string](Get-Content -LiteralPath (Join-Path $repoRoot "tools\layouts\$(Get-Layout).json") -Raw | ConvertFrom-Json).glass } catch { }
    if ($GlassNight.ContainsKey($g)) { $GlassNight[$g] } else { 'F2' }
}
function Update-TelemetryGlass($mod) {
    if (-not (Test-Theme $mod)) { return $true }
    if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) { return $true }
    Invoke-PyBake 'the telemetry glass' @((Join-Path $repoRoot 'tools\set_telemetry_glass.py'), $mod.Path, (Get-TelemetryAlpha))
}
# A theme = a DarkMode-group mod that ships its own HUD scene. Only Quick Wheelspins sits in the group too (it shares the
# wheelspin pages, so only one of them can be in), but it's stock menus: none of the theme bakes are for it.
function Test-Theme($mod) {
    $mod.Group -eq 'VCCC-DarkMode' -and (Test-Path -LiteralPath (Join-Path $mod.Path 'mediapc\UI\Scenes\Anthem\A_Hud.xaml'))
}
function Update-Wheelspin($mod) {
    if (-not (Test-Theme $mod)) { return $true }
    if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) { return $true }
    Invoke-PyBake 'the wheelspin speed' @((Join-Path $repoRoot 'tools\set_wheelspin.py'), $mod.Path, (Get-Wheelspin))
}
# What the windows show for each pick. The saved files and the bake tools keep the short internal names; the windows get
# these (ListJson), and the -Set* modes take either.
$ShownNames = @{
    screen    = [ordered]@{ 'Ultrawide 21:9' = '3840x1600'; 'Widescreen 16:9' = '16:9' }
    angle     = [ordered]@{ 'Vanilla (tilted 60)' = 'Vanilla' }
    roads     = [ordered]@{ 'Vanilla (full width)' = 'Stock'; '3/4 width' = 'Snug'; 'Half width' = 'Balanced'; 'Thin lines' = 'Thin' }
    marker    = [ordered]@{ 'Vanilla (green dots)' = 'Vanilla'; 'Purple chevron' = 'Chevron'; 'Amber chevron' = 'Amber chevron'; 'Amber car' = 'Car'; 'Car with glow' = 'Car glow'; 'Car, glow at night' = 'Car day/night' }
    fx        = [ordered]@{ 'No effects' = 'Off'; 'Sparks' = 'Spark' }
    arrowsize = [ordered]@{ 'Normal' = 'normal'; 'Large 1.4x (test)' = 'large' }
    wheelspin = [ordered]@{ 'Vanilla (full spin)' = 'vanilla'; 'Quick' = 'quick' }
    layout    = [ordered]@{}
}
foreach ($ly in $Layouts) {
    $lbl = $ly
    try { $j = Get-Content -LiteralPath (Join-Path $repoRoot "tools\layouts\$ly.json") -Raw | ConvertFrom-Json; if ($j.label) { $lbl = [string]$j.label } } catch { }
    $ShownNames.layout[$lbl] = $ly
}
function ConvertTo-Shown([string]$Setting, [string]$Value) {
    $m = $ShownNames[$Setting]
    foreach ($k in $m.Keys) { if ($m[$k] -eq $Value) { return $k } }
    $Value
}
function ConvertFrom-Shown([string]$Setting, [string]$Value) {
    # a shown name or the internal one -> the internal one ($Value back if it's neither, so the caller's check refuses it)
    $m = $ShownNames[$Setting]
    foreach ($k in $m.Keys) { if ($k -eq $Value -or $m[$k] -eq $Value) { return $m[$k] } }
    $Value
}
function Get-Compass {
    $f = Join-Path $cfg.BackupRoot 'compass.json'
    $r = ''
    try { $r = [string](Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).compass } catch { }
    if ($CompassModes -contains $r) { @($CompassModes | Where-Object { $_ -eq $r })[0] } else { 'Off' }
}
function Get-Angle {
    $f = Join-Path $cfg.BackupRoot 'angle.json'
    $a = ''
    try { $a = [string](Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).angle } catch { }
    if ($Angles.Contains($a)) { $a } else { 'Vanilla' }
}
function Get-MapArt {
    $path = Join-Path $cfg.BackupRoot 'mapart.json'
    try {
        $pick = [string](Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json).mapArt
        if ($pick -in 'pause', 'pause-preloaded', 'classic-soft') { return $pick }
    } catch { }
    'hud'
}
function Update-MinimapArtwork($mod, [string]$Pick) {
    if ($Pick -eq 'hud' -and (Get-Layout) -eq 'Classic') { $Pick = 'classic' }
    $zip = Join-Path $mod.Path 'mediapc\UI.zip'
    Invoke-PyBake 'the minimap artwork' @((Join-Path $repoRoot 'tools\set_minimap_background.py'), $zip, $Pick)
}

function Update-MinimapAngle($mod) {
    if ($mod.Name -ne 'VCCC-Minimap') { return }
    if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) { return }
    $zip = Join-Path $mod.Path 'mediapc\UI.zip'
    if (-not (Test-Path -LiteralPath $zip)) { return }
    $pick = Get-Angle
    $a = @((Join-Path $repoRoot 'tools\set_minimap_angle.py'), $zip, $Angles[$pick])
    $layout = Get-Layout
    if ($RoadsOnly -contains $pick) { $a += '--roads' }
    # Choose the terrain pass first. The angle tool only tints the legacy HUD pass.
    $artworkOk = Update-MinimapArtwork $mod (Get-MapArt)
    # one result per bake, so a setting change only rolls back when its own bake failed
    @{
        Artwork = $artworkOk
        Angle  = (Invoke-PyBake 'the minimap angle' $a)
        Roads  = (Invoke-PyBake 'the minimap road width' @((Join-Path $repoRoot 'tools\set_minimap_roads.py'), $zip, (Get-Roads)))
        Marker = (Invoke-PyBake 'the minimap marker' @((Join-Path $repoRoot 'tools\set_minimap_marker.py'), $zip, (Get-Marker)))
        Night  = (Invoke-PyBake 'the map mode' @((Join-Path $repoRoot 'tools\set_minimap_night.py'), $zip, $NightModes[(Get-Night)]))
        Layout = (Invoke-PyBake 'the minimap layout' @((Join-Path $repoRoot 'tools\set_minimap_layout.py'), $zip, $layout))
        ArrowSize = (Invoke-PyBake 'the player arrow size' @((Join-Path $repoRoot 'tools\set_minimap_arrow_size.py'), $zip, (Get-ArrowSize)))
        # after the layout: it's placed for where the layout puts the map, and for the screen
        Compass = (Invoke-PyBake 'the compass' (@((Join-Path $repoRoot 'tools\set_minimap_compass.py'), $zip, (Get-Compass).ToLower(), '--layout', (Get-Layout), '--screen', (Get-Screen)) + $(if ($asp = Get-ScreenAspect) { @('--aspect', $asp) } else { @() })))
    }
}
# HUD effects (the window's FX dropdown and intensity slider): baked into the HUD mods right before they go in,
# like the angle. Kept per PC in <BackupRoot>\fx.json. tools\set_fx.py does the baking; files without FX keys are left alone.
$FxPacks = @('Off', 'Spark')   # Signal and Glint were never seen in game: gone
$FxGroups = @('VCCC-Minimap', 'VCCC-SkillHUD', 'VCCC-Speedo', 'VCCC-DarkMode')
function Get-Fx {
    $f = Join-Path $cfg.BackupRoot 'fx.json'
    $d = $null
    try { $d = Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json } catch { }
    # defaults = the look the HUD already had (the sparks, full strength), so nothing changes until you pick
    $pack = if ($d -and $FxPacks -contains [string]$d.pack) { [string]$d.pack } else { 'Spark' }
    $lvl = 100
    if ($d -and $null -ne $d.intensity) { try { $lvl = [Math]::Max(0, [Math]::Min(100, [int]$d.intensity)) } catch { } }
    [pscustomobject]@{ Pack = $pack; Intensity = $lvl }
}
function Update-Fx($mod) {
    if ($FxGroups -notcontains $mod.Group) { return }
    if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) { return }
    $fx = Get-Fx
    [void](Invoke-PyBake 'the HUD effects' @((Join-Path $repoRoot 'tools\set_fx.py'), $mod.Path, $fx.Pack, $fx.Intensity))
}
# Event score box (open drift, PR stunts, zones): the game's spot or the top-left column. Baked into DarkMode's
# A_Hud at install by tools\set_event_score.py; kept per PC in <BackupRoot>\eventscore.json.
$EventScores = [ordered]@{ 'Vanilla (under the car)' = 'game'; 'Top-left column' = 'topleft'; 'In the map corner' = 'mapcorner' }
function Get-EventScore {
    $f = Join-Path $cfg.BackupRoot 'eventscore.json'
    $e = ''
    try { $e = [string](Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).eventScore } catch { }
    if ($e -eq 'Top left') { $e = 'Top-left column' } elseif ($e -eq 'Game default') { $e = 'Vanilla (under the car)' }   # old names
    if ($EventScores.Contains($e)) { @($EventScores.Keys | Where-Object { $_ -eq $e })[0] } else { 'Vanilla (under the car)' }
}
function Update-EventScore($mod) {
    if (-not (Test-Theme $mod)) { return }
    if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) { return }
    [void](Invoke-PyBake 'the event score spot' @((Join-Path $repoRoot 'tools\set_event_score.py'), $mod.Path, $EventScores[(Get-EventScore)]))
}
function Update-ThemeLayout($mod) {
    # the theme half of the minimap Layout pick (Tight: radar, convoy list, speedo one grid line from the edges)
    if (-not (Test-Theme $mod)) { return }
    if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) { return }
    [void](Invoke-PyBake 'the theme layout' @((Join-Path $repoRoot 'tools\set_theme_layout.py'), $mod.Path, (Get-Layout)))
}
# UI scale (the game's User Interface Scale): everything of ours was measured at 66%, so tools\set_hud_size.py scales our
# pieces by 66 / this about the corner each hangs from, and they land where they do at 66%. Kept per PC in
# <BackupRoot>\uiscale.json.
$UiScales = @('50', '55', '60', '66', '70', '75', '80', '85', '90', '95', '100')
function Get-UiScale {
    $f = Join-Path $cfg.BackupRoot 'uiscale.json'
    $u = ''
    try { $u = [string](Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).uiScale } catch { }
    if ($UiScales -contains $u) { $u } else { '66' }
}
function Update-UiScale($mod) {
    if (-not (Test-Theme $mod) -and $mod.Name -ne 'VCCC-Minimap') { return $true }
    if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) { return $true }
    if ((Test-Theme $mod)) { Update-ScreenLayout $mod }   # the car select card's shift depends on the scale
    Invoke-PyBake 'the UI scale' @((Join-Path $repoRoot 'tools\set_hud_size.py'), $mod.Path, (Get-UiScale))
}
function Update-LoadingTips($mod) {
    if ($mod.Name -ne 'VCCC-LoadingScreens') { return }
    if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) { return }
    [void](Update-LoadingXaml)
}
# More themes than the game has loading videos: each storyboard names a home slot, mod.json
# "slots" says which theme's video is in each slot right now (tools\stage_theme.ps1 keeps it),
# and T swaps a theme in when its slot holds another one.
function Get-LoadingSlots {
    $h = @{}
    $meta = Join-Path $ModsPath 'VCCC-LoadingScreens\mod.json'
    if (Test-Path -LiteralPath $meta) {
        try { $j = Get-Content -LiteralPath $meta -Raw | ConvertFrom-Json; if ($j.slots) { foreach ($p in $j.slots.PSObject.Properties) { $h[$p.Name] = [string]$p.Value } } } catch { }
    }
    $h
}
function Get-LoadingThemes {
    # Ready = rendered (work\themes\<name>\out) or already sitting in its slot. Sorted by slot,
    # the slot's original theme before the extra one sharing it.
    $dir = Join-Path $repoRoot 'tools\storyboards'
    $slots = Get-LoadingSlots
    $list = @(Get-ChildItem -LiteralPath $dir -Filter *.json -ErrorAction SilentlyContinue | ForEach-Object {
        try {
            $j = Get-Content -LiteralPath $_.FullName -Raw | ConvertFrom-Json
            $out = Join-Path $repoRoot "work\themes\$($j.name)\out"
            $rendered = (Test-Path -LiteralPath (Join-Path $out 'pgc3556_start_screen_01.bk2')) -and (Test-Path -LiteralPath (Join-Path $out 'hires\pgc3556_start_screen_01.bk2'))
            $staged = $slots[[string]$j.slot] -eq [string]$j.name
            [pscustomobject]@{ Name = [string]$j.name; Slot = [string]$j.slot; Extra = [bool]$j.dirs.C; Staged = $staged; Ready = ($rendered -or $staged) }
        } catch { }
    } | Where-Object { $_.Slot } | Sort-Object Slot, Extra, Name)
    $list
}
function Get-LoadingThemeNow {
    $meta = Join-Path $ModsPath 'VCCC-LoadingScreens\mod.json'
    if (-not (Test-Path -LiteralPath $meta)) { return $null }
    $j = Get-Content -LiteralPath $meta -Raw | ConvertFrom-Json
    $slot = if ($j.theme) { [string]$j.theme } else { 'pgc3600_loading_1' }
    $name = (Get-LoadingSlots)[$slot]
    $pick = if ($name) { { $_.Name -eq $name } } else { { $_.Slot -eq $slot -and -not $_.Extra } }
    $t = Get-LoadingThemes | Where-Object $pick | Select-Object -First 1
    if ($t) { $t } else { [pscustomobject]@{ Name = $slot; Slot = $slot } }
}
function Step-LoadingTheme($mods, [string]$Target) {
    $modDir = Join-Path $ModsPath 'VCCC-LoadingScreens'
    if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) { $script:Trouble = $true; Write-Host (L 'theme_repo_only') -ForegroundColor Yellow; return }
    if (-not (Test-Path -LiteralPath $modDir)) { $script:Trouble = $true; Write-Host (L 'theme_no_mod') -ForegroundColor Yellow; return }
    $themes = @(Get-LoadingThemes | Where-Object Ready)
    if (-not $themes) { $script:Trouble = $true; Write-Host (L 'theme_none') -ForegroundColor Yellow; return }
    $now = Get-LoadingThemeNow
    if ($Target) {
        # a theme picked by name (the window's dropdown); already the one in use = nothing to do
        $next = $themes | Where-Object Name -eq $Target | Select-Object -First 1
        if (-not $next) { $script:Trouble = $true; Write-Host (L 'theme_none') -ForegroundColor Yellow; return }
        if ($now -and $now.Name -eq $next.Name) { Write-Host (L 'theme_now' $next.Name $next.Slot) -ForegroundColor Magenta; return }
    } else {
        $i = [array]::IndexOf(@($themes | ForEach-Object Name), $now.Name)
        $next = $themes[($i + 1) % $themes.Count]
    }
    $metaPath = Join-Path $modDir 'mod.json'
    if (-not $next.Staged) {
        # its slot holds another theme: hard-link this one's videos in (instant), redeploy below
        Write-Host (L 'theme_swap' $next.Name $next.Slot) -ForegroundColor DarkGray
        & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repoRoot 'tools\stage_theme.ps1') -Name $next.Name | Out-Null
        if ($LASTEXITCODE) { $script:Trouble = $true; Write-Host (L 'theme_swap_failed' $next.Name) -ForegroundColor Yellow; return }
    }
    # read after the swap: stage_theme updated "slots", and that stays true even if the XAML step fails
    $before = [IO.File]::ReadAllText($metaPath)
    $j = $before | ConvertFrom-Json
    $j | Add-Member -NotePropertyName theme -NotePropertyValue $next.Slot -Force
    [IO.File]::WriteAllText($metaPath, (($j | ConvertTo-Json -Compress -Depth 4) -replace '\\u0027', "'"), [Text.UTF8Encoding]::new($false))
    # no new XAML, no new theme: put mod.json back so the two never disagree
    if (-not (Update-LoadingXaml)) { $script:Trouble = $true; [IO.File]::WriteAllText($metaPath, $before, [Text.UTF8Encoding]::new($false)); return }
    Write-Host (L 'theme_now' $next.Name $next.Slot) -ForegroundColor Magenta
    $mod = $mods | Where-Object Name -eq 'VCCC-LoadingScreens' | Select-Object -First 1
    if ($mod -and $mod.State -ne 'available') {
        if (Get-Process -Name $cfg.GameProcess -ErrorAction SilentlyContinue) { $script:Trouble = $true; Write-Host (L 'theme_game_running') -ForegroundColor Yellow; return }
        Invoke-Safely { & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $modDir -Reinstall @cfgArgs | ForEach-Object { "  $_" } }
    }
}

# The window's setting changes: mods now out of date go back in with every per-PC setting baked, or, while
# Forza runs, wait for Fix (said plainly, and the window shows CHECK THE LOG instead of SUCCESS).
function Reinstall-Pending($pending) {
    $pending = @($pending)
    if (-not $pending) { return }
    if (Get-Process -Name $cfg.GameProcess -ErrorAction SilentlyContinue) { $script:Trouble = $true; Write-Host (L 'set_pending') -ForegroundColor Yellow; return }
    foreach ($m in $pending) { Invoke-Safely { Update-AllBakes $m; & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $m.Path -Reinstall @cfgArgs | ForEach-Object { "  $_" } } }
}
function Invoke-Safely([scriptblock]$Action) {
    try { & $Action }
    catch { $script:Trouble = $true; Write-Host ''; Write-Host (L 'stopped' $_.Exception.Message) -ForegroundColor Red }
}
# The window's jobs end with this: 0 = all went in, 2 = something stopped part way (the window says "check the log").
function Exit-Job { if ($script:Trouble) { exit 2 } exit 0 }

$banner = @(
    '  __     _____ ____  _____ ____ _   _ _____ ____ _  __',
    '  \ \   / /_ _| __ )| ____/ ___| | | | ____/ ___| |/ /',
    '   \ \ / / | ||  _ \|  _|| |   | |_| |  _|| |   | '' / ',
    '    \ V /  | || |_) | |__| |___|  _  | |__| |___| . \ ',
    '     \_/  |___|____/|_____\____|_| |_|_____\____|_|\_\'
)
function Get-Tier([int]$order) {
    # menu sections, by mod.json "order"; the key, L turns it into the heading
    if ($order -lt 30) { 'tier_core' } elseif ($order -lt 50) { 'tier_big' } elseif ($order -lt 70) { 'tier_visual' } else { 'tier_qol' }
}

function Write-Banner {
    # pink -> violet -> cyan, left to right, where the console takes 24-bit colour; plain colours per line otherwise
    $vt = $false
    try { $vt = [bool]$Host.UI.SupportsVirtualTerminal -and -not [Console]::IsOutputRedirected } catch { }
    if ($vt) {
        $e = [char]27
        foreach ($l in $banner) {
            $sb = New-Object Text.StringBuilder
            $n = [Math]::Max(1, $l.Length - 1)
            for ($c = 0; $c -lt $l.Length; $c++) {
                $f = $c / $n
                if ($f -lt 0.5) { $g = $f / 0.5; $r = 255 - 105 * $g; $gr = 43 + 47 * $g; $b = 214 + 41 * $g }
                else { $g = ($f - 0.5) / 0.5; $r = 150 - 86 * $g; $gr = 90 + 110 * $g; $b = 255 }
                [void]$sb.Append("$e[38;2;$([int]$r);$([int]$gr);$([int]$b)m").Append($l[$c])
            }
            [void]$sb.Append("$e[0m")
            Write-Host $sb.ToString()
        }
    } else {
        $cols = 'Magenta', 'Magenta', 'DarkMagenta', 'Blue', 'Cyan'
        for ($k = 0; $k -lt $banner.Count; $k++) { Write-Host $banner[$k] -ForegroundColor $cols[[Math]::Min($k, $cols.Count - 1)] }
    }
}

function Get-MenuGroups($mods) {
    # one numbered entry per mod; its options (variantOf) sit under it as A, B, C...
    $byBase = [ordered]@{}
    foreach ($m in $mods) {
        $base = if ($m.VariantOf -and @($mods | Where-Object Name -eq $m.VariantOf).Count) { $m.VariantOf } else { $m.Name }
        if (-not $byBase.Contains($base)) { $byBase[$base] = New-Object System.Collections.ArrayList }
        [void]$byBase[$base].Add($m)
    }
    $out = New-Object System.Collections.ArrayList
    foreach ($k in $byBase.Keys) {
        $list = @($byBase[$k] | Where-Object Name -eq $k) + @($byBase[$k] | Where-Object Name -ne $k)
        [void]$out.Add($list)
    }
    # experimental mods (not confirmed in game) go last, in their own section
    $done = @($out | Where-Object { -not $_[0].Experimental }) + @($out | Where-Object { $_[0].Experimental })
    , $done
}

function Get-StateLook($m) {
    if ($m.Retired) { return @((L 'label_installed'), 'DarkYellow') }
    switch ($m.State) {
        'installed' { return @((L 'label_installed'), 'Green') }
        'broken' { if ($m.UpdateOnly) { return @((L 'label_update'), 'Cyan') } else { return @((L 'label_broken'), 'Yellow') } }
        default { return @((L 'label_available'), 'Gray') }
    }
}

function Write-ModNotes($m, $mods, [string]$Indent) {
    if ($m.Retired) {
        $hint = if ($m.VariantOf) { L 'retired_hint_variant' (Get-Title $m.VariantOf) } else { L 'retired_hint' }
        Write-Host ($Indent + $hint) -ForegroundColor DarkYellow
    } elseif ($m.State -eq 'broken') {
        $n = @($m.Problems).Count
        if ($m.UpdateOnly) { Write-Host ($Indent + (L 'n_updated' $n)) -ForegroundColor Cyan }
        else { Write-Host ($Indent + (L 'n_undone' $n)) -ForegroundColor Yellow }
    }
    if ($m.Description -and -not $m.Retired) { Write-Host ($Indent + $m.Description) -ForegroundColor DarkGray }
    if ($m.Hint -and -not $m.Retired) { Write-Host ($Indent + '> ' + $m.Hint) -ForegroundColor DarkCyan }
}

function Write-ModList($groups, $mods) {
    $lastTier = $null
    for ($gi = 0; $gi -lt $groups.Count; $gi++) {
        $g = @($groups[$gi]); $base = $g[0]
        $tier = if ($base.Experimental) { 'tier_experimental' } else { Get-Tier $base.Order }
        if ($tier -ne $lastTier) { Write-Host ''; Write-Host (Format-Rule (L $tier)) -ForegroundColor DarkCyan; $lastTier = $tier }
        $flags = ''
        if ($base.OptIn) { $flags += '   (' + (L 'tag_optin') + ')' }
        if ($g.Count -eq 1) {
            $look = Get-StateLook $base
            if ($base.Retired) { $flags = '   (' + (L 'tag_retired') + ')' }
            Write-Host (' {0,2}) {1} {2}{3}' -f ($gi + 1), (Format-Pad $look[0] $labelWidth), $base.Title, $flags) -ForegroundColor $look[1]
            Write-ModNotes $base $mods '       '
            continue
        }
        $on = -1
        for ($j = 0; $j -lt $g.Count; $j++) { if ($g[$j].State -ne 'available') { $on = $j; break } }
        $mark = if ($on -ge 0) { '   [' + (L 'menu_using' ('{0}{1}' -f ($gi + 1), [char](65 + $on))) + ']' } else { '' }
        Write-Host (' {0,2}) {1}{2}{3}' -f ($gi + 1), $base.Title, $flags, $mark) -ForegroundColor $(if ($on -ge 0) { 'Green' } else { 'White' })
        for ($j = 0; $j -lt $g.Count; $j++) {
            $m = $g[$j]
            $look = Get-StateLook $m
            $name = if ($j -eq 0) { $m.Title } elseif ($m.Title.StartsWith($base.Title + '-')) { $m.Title.Substring($base.Title.Length + 1) } else { $m.Title }
            $rt = if ($m.Retired) { '   (' + (L 'tag_retired') + ')' } elseif ($m.Experimental -and -not $base.Experimental) { '   (' + (L 'tag_experimental') + ')' } else { '' }
            Write-Host ('      {0}  {1} {2}{3}' -f [char](65 + $j), (Format-Pad $look[0] $labelWidth), $name, $rt) -ForegroundColor $look[1]
            Write-ModNotes $m $mods '            '
        }
    }
}

function Resolve-Pick([string]$Tok, $groups) {
    # "4", "4b", "4B!" -> @{ Mod; Group; Yes; Err }. Mod is $null when a group with options was named without a letter.
    if ($Tok -notmatch '^(\d+)([A-Za-z])?(!)?$') { return @{ Err = 'unknown_choice' } }
    $n = [int]$Matches[1]; $letter = $Matches[2]; $yes = [bool]$Matches[3]
    if ($n -lt 1 -or $n -gt $groups.Count) { return @{ Err = 'no_such_mod' } }
    $g = @($groups[$n - 1])
    if ($letter) {
        $j = [int][char]$letter.ToUpper() - 65
        if ($j -lt 0 -or $j -ge $g.Count) { return @{ Err = 'no_such_mod' } }
        return @{ Mod = $g[$j]; Group = $g; Yes = $yes; No = $n }
    }
    if ($g.Count -eq 1) { return @{ Mod = $g[0]; Group = $g; Yes = $yes; No = $n } }
    return @{ Mod = $null; Group = $g; Yes = $yes; No = $n }
}

function Invoke-Pick($m, $mods, [switch]$Yes, [switch]$Toggle) {
    # install it (or switch to it from its other version), repair it; with -Toggle an installed pick is removed
    if ($m.Retired) { Invoke-Safely { Remove-One $m }; return }
    switch ($m.State) {
        'available' {
            $sibling = Get-InstalledSibling $m $mods
            if ($sibling) { Invoke-Safely { Switch-One $sibling $m -Yes:$Yes } } else { Invoke-Safely { Install-One $m -Yes:$Yes } }
        }
        'installed' { if ($Toggle) { Invoke-Safely { Remove-One $m } } else { Write-Host (L 'multi_already' $m.Title) -ForegroundColor DarkGray } }
        'broken' {
            if ($Yes) { Invoke-Safely { Reinstall-One $m -Yes } ; return }
            $a = "$(Read-Host (L 'prompt_broken' $m.Title))".Trim()
            if ($a -match '^r$') { Invoke-Safely { Reinstall-One $m } }
            elseif ($a -match '^x$') { Invoke-Safely { Remove-One $m } }
        }
    }
}

# Main VML's custom HUD is one fixed preset. The independent installers still use the same settings files.
$customHudConfig = [ordered]@{
    layout = @{ layout = 'Classic' }
    marker = @{ marker = 'Amber chevron' }
    roads = @{ roads = 'Snug' }
    night = @{ night = 'Light mode' }
    compass = @{ compass = 'On' }
    arrowsize = @{ arrowSize = 'normal' }
    customhud = @{ revision = 21 }
}
function Test-CustomHudReady {
    foreach ($name in $customHudConfig.Keys) {
        $entry = $customHudConfig[$name]
        $key = @($entry.Keys)[0]
        try {
            $path = Join-Path $cfg.BackupRoot "$name.json"
            $actual = Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($actual.$key -ne $entry[$key]) { return $false }
        } catch { return $false }
    }
    $true
}
function Set-CustomHudPreset($mods) {
    if (Get-Process -Name $cfg.GameProcess -ErrorAction SilentlyContinue) { throw (L 'close_game_first') }
    if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) {
        throw 'The custom HUD requires the launcher''s own mods folder.'
    }
    $targets = @($mods | Where-Object { $_.Name -in 'VCCC-Minimap', 'VCCC-DarkMode-Silver' -and -not $_.Retired })
    if ($targets.Count -ne 2) { throw 'The custom minimap and Black Ice files are both required.' }
    $saved = [ordered]@{}
    try {
        foreach ($name in $customHudConfig.Keys) {
            $path = Join-Path $cfg.BackupRoot "$name.json"
            $saved[$path] = if ([IO.File]::Exists($path)) { ,([IO.File]::ReadAllBytes($path)) } else { $null }
            $json = $customHudConfig[$name] | ConvertTo-Json -Compress
            [IO.File]::WriteAllText($path, $json, [Text.UTF8Encoding]::new($false))
        }
        foreach ($mod in $targets) { Update-AllBakes $mod }
    } catch {
        foreach ($path in $saved.Keys) {
            if ($null -eq $saved[$path]) { [IO.File]::Delete($path) }
            else { [IO.File]::WriteAllBytes($path, $saved[$path]) }
        }
        foreach ($mod in $targets) { Invoke-Safely { Update-AllBakes $mod } }
        throw
    }
    Write-Host (L 'gui_simple_classic_amber')
}

# ---- non-interactive modes for the window installer: one job, output on stdout, then exit ----
if ($ListJson -or $PlanJson -or $ApplySelection -or $Fix -or $RemoveAll -or $NextTheme -or $SetTheme -or $SetAngle -or $SetRoads -or $SetMarker -or $SetLayout -or $SetNight -or $SetScreen -or $SetFx -or $SetFxIntensity -or $SetEventScore -or $SetUiScale -or $SetCompass -or $SetArrowSize -or $SetWheelspin -or $SetCustomHud -or $SetMapArt) {
    try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false } catch { }
    $script:ProgressOn = [bool]$ListJson   # the window's bar fills while the list's mods are checked
    Send-Line 'hint' (L 'scan_hint')
    $mods = @(Get-ModList)
    $script:ProgressOn = $false
    if (-not ($SetCustomHud -or $SetMapArt -or $SetNight -or $SetCompass -or $SetArrowSize -or $SetWheelspin -or $ListJson -or $PlanJson -or $ApplySelection -or $RemoveAll)) { Update-LegacyNight $mods; $mods = @(Get-ModList) }
    function Write-JsonResult([string]$Json) {
        # a file is the safe route: piped output of a long single line can come back broken into pieces
        if ($JsonOut) { [IO.File]::WriteAllText($JsonOut, $Json, (New-Object System.Text.UTF8Encoding $false)) }
        else { [Console]::Out.Write($Json) }
    }
    function Read-Selection([string]$Path) {
        # {"name": "...", "exact": true, "mods": ["ModA", "ModB-Variant", ...]}: the whole wanted state
        Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
    }
    if ($ListJson) {
        $verFile = Join-Path (Split-Path $PSScriptRoot -Parent) 'VERSION'
        $ver = if (Test-Path -LiteralPath $verFile) { (Get-Content -LiteralPath $verFile -TotalCount 1).Trim() } else { '?' }
        $catOf = @{}
        foreach ($m in $mods) { if (-not $m.VariantOf) { $catOf[$m.Name] = $m.Category } }
        $theme = $null
        try { $lt = Get-LoadingThemeNow; if ($lt) { $theme = $lt.Name } } catch { }
        $out = [ordered]@{
            customHudReady = (Test-CustomHudReady)
            mapArt = (Get-MapArt)
            version  = $ver
            build    = (Get-Build)
            gamePath = [string]$cfg.GamePath
            running  = [bool](Get-Process -Name $cfg.GameProcess -ErrorAction SilentlyContinue)
            lang     = [string]$Lang
            theme    = $theme
            themes   = @(try { Get-LoadingThemes | Where-Object Ready | ForEach-Object { $_.Name } } catch { })
            screen   = ConvertTo-Shown 'screen' (Get-Screen)
            screens  = @($ShownNames.screen.Keys)
            angle    = ConvertTo-Shown 'angle' (Get-Angle)
            angles   = @($ShownNames.angle.Keys)
            roads    = ConvertTo-Shown 'roads' (Get-Roads)
            roadWidths = @($ShownNames.roads.Keys)
            marker   = ConvertTo-Shown 'marker' (Get-Marker)
            markers  = @($ShownNames.marker.Keys)
            layout   = ConvertTo-Shown 'layout' (Get-Layout)
            layouts  = @($ShownNames.layout.Keys)
            arrowSize = ConvertTo-Shown 'arrowsize' (Get-ArrowSize)
            arrowSizes = @($ShownNames.arrowsize.Keys)
            wheelspin = ConvertTo-Shown 'wheelspin' (Get-Wheelspin)
            wheelspins = @($ShownNames.wheelspin.Keys)
            night    = Get-Night
            nightModes = @($NightModes.Keys)
            fx       = ConvertTo-Shown 'fx' (Get-Fx).Pack
            fxPacks  = @($ShownNames.fx.Keys)
            fxIntensity = (Get-Fx).Intensity
            eventScore = Get-EventScore
            eventScores = @($EventScores.Keys)
            uiScale  = Get-UiScale
            compass  = Get-Compass
            compassModes = @($CompassModes)
            uiScales = @($UiScales)
            text     = $Text
            mods     = @($mods | ForEach-Object {
                $cat = if ($_.Category) { $_.Category } elseif ($catOf.ContainsKey($_.Group)) { $catOf[$_.Group] } else { '' }
                [ordered]@{
                    name = $_.Name; title = $_.Title; group = $_.Group; variantOf = $_.VariantOf; order = $_.Order; category = $cat
                    state = $_.State; updateOnly = $_.UpdateOnly; experimental = $_.Experimental; optIn = $_.OptIn; retired = $_.Retired
                    hasDll = $_.HasDll; description = [string]$_.Description; hint = [string]$_.Hint; details = [string]$_.Details; problems = @($_.Problems).Count
                    optionLabel = [string]$_.OptionLabel
                }
            })
            profileDirectory = Join-Path $cfg.BackupRoot 'profiles'
            profiles = @(Get-Profiles | ForEach-Object {
                [ordered]@{ name = [string]$_.name; summary = [string]$_.summary; desired = @((Get-ProfileDesired $_ $mods).Values | ForEach-Object { $_.Name }) }
            })
        }
        Write-JsonResult ($out | ConvertTo-Json -Depth 6 -Compress)
        exit 0
    }
    if ($SetMapArt) {
        Invoke-Safely {
            if (Get-Process -Name $cfg.GameProcess -ErrorAction SilentlyContinue) { throw (L 'close_game_first') }
            if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) {
                throw 'The minimap artwork uses the launcher''s own mods folder.'
            }
            $minimap = $mods | Where-Object { $_.Name -eq 'VCCC-Minimap' -and -not $_.Retired } | Select-Object -First 1
            if (-not $minimap) { throw 'The standard custom minimap files are required.' }
            if (Update-MinimapArtwork $minimap $SetMapArt) {
                $path = Join-Path $cfg.BackupRoot 'mapart.json'
                $json = @{ mapArt = $SetMapArt } | ConvertTo-Json -Compress
                [IO.File]::WriteAllText($path, $json, [Text.UTF8Encoding]::new($false))
                Write-Host "Minimap artwork set to $SetMapArt."
            }
        }
        Exit-Job
    }
    if ($SetCustomHud) {
        Invoke-Safely { Set-CustomHudPreset $mods }
        Exit-Job
    }
    if ($PlanJson) {
        Invoke-Safely {
            $selection = Read-Selection $PlanJson
            Assert-Selection $selection $mods
            $plan = Get-ProfilePlan $selection $mods
            $out = [ordered]@{
                remove    = @($plan.Remove | ForEach-Object { $_.Title })
                switch    = @($plan.Switch | ForEach-Object { [ordered]@{ from = $_.From.Title; to = $_.To.Title } })
                install   = @($plan.Install | ForEach-Object { [ordered]@{ title = $_.Title; dll = $_.HasDll } })
                reinstall = @($plan.Reinstall | ForEach-Object { $_.Title })
                unknown   = @($plan.Unknown)
            }
            Write-JsonResult ($out | ConvertTo-Json -Depth 4 -Compress)
        }
        Exit-Job
    }
    if ($ApplySelection) {
        Invoke-Safely {
            $selection = Read-Selection $ApplySelection
            Assert-Selection $selection $mods
            Invoke-Profile $selection $mods -Yes
        }
        Exit-Job
    }
    if ($Fix) {
        $todo = @($mods | Where-Object { $_.State -eq 'broken' -and -not $_.Retired })
        $script:ProgressOn = $true; $n = 0
        foreach ($m in $todo) { Send-Line 'status' (L 'status_update' $m.Title); Invoke-Safely { Reinstall-One $m -Yes }; $n++; Send-Progress $n $todo.Count }
        Exit-Job
    }
    if ($RemoveAll) {
        # a tick for each mod Restore-Vanilla reports gone
        $script:ProgressOn = $true; $script:Gone = 0; $all = @(Get-InstallRecords $cfg).Count
        Invoke-Safely { & "$PSScriptRoot\Restore-Vanilla.ps1" -All @cfgArgs | ForEach-Object { if ("$_" -match '^Uninstalled ') { $script:Gone++; Send-Progress $script:Gone $all }; "  $_" } }
        Exit-Job
    }
    if ($NextTheme) { Invoke-Safely { Step-LoadingTheme $mods }; Exit-Job }
    if ($SetTheme) { Invoke-Safely { Step-LoadingTheme $mods $SetTheme }; Exit-Job }
    if ($SetEventScore) {
        if ($SetEventScore -eq 'Top left') { $SetEventScore = 'Top-left column' } elseif ($SetEventScore -eq 'Game default') { $SetEventScore = 'Vanilla (under the car)' }
        if (-not $EventScores.Contains($SetEventScore)) { Write-Host "Unknown event score spot: $SetEventScore"; exit 1 }
        $SetEventScore = @($EventScores.Keys | Where-Object { $_ -eq $SetEventScore })[0]
        $f = Join-Path $cfg.BackupRoot 'eventscore.json'
        [IO.File]::WriteAllText($f, ([ordered]@{ eventScore = $SetEventScore } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
        foreach ($m in $mods | Where-Object { (Test-Theme $_) -and -not $_.Retired }) { Update-EventScore $m }
        Write-Host (L 'gui_event_set' $SetEventScore)
        Reinstall-Pending (Get-ModList | Where-Object { (Test-Theme $_) -and $_.State -eq 'broken' -and -not $_.Retired })
        Exit-Job
    }
    if ($SetFx -or $SetFxIntensity) {
        $fx = Get-Fx
        $pack = $fx.Pack; $lvl = $fx.Intensity
        if ($SetFx) {
            $SetFx = ConvertFrom-Shown 'fx' $SetFx
            if ($FxPacks -notcontains $SetFx) { Write-Host "Unknown FX pack: $SetFx"; exit 1 }
            $pack = $SetFx
        }
        if ($SetFxIntensity) {
            $n = 0
            if (-not [int]::TryParse($SetFxIntensity, [ref]$n)) { Write-Host "Bad FX intensity: $SetFxIntensity"; exit 1 }
            $lvl = [Math]::Max(0, [Math]::Min(100, $n))
        }
        $f = Join-Path $cfg.BackupRoot 'fx.json'
        [IO.File]::WriteAllText($f, ([ordered]@{ pack = $pack; intensity = $lvl } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
        foreach ($m in $mods | Where-Object { $FxGroups -contains $_.Group -and -not $_.Retired }) { Update-Fx $m }
        if ($SetFx) { Write-Host (L 'gui_fx_set' (ConvertTo-Shown 'fx' $pack)) } else { Write-Host (L 'gui_fx_level_set' $lvl) }
        Reinstall-Pending (Get-ModList | Where-Object { $FxGroups -contains $_.Group -and $_.State -eq 'broken' -and -not $_.Retired })
        Exit-Job
    }
    if ($SetAngle) {
        $SetAngle = ConvertFrom-Shown 'angle' $SetAngle
        if (-not $Angles.Contains($SetAngle)) { Write-Host "Unknown angle: $SetAngle"; exit 1 }
        $f = Join-Path $cfg.BackupRoot 'angle.json'
        $before = if (Test-Path -LiteralPath $f) { [IO.File]::ReadAllText($f) } else { $null }
        [IO.File]::WriteAllText($f, ([ordered]@{ angle = $SetAngle } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
        $mm = $mods | Where-Object { $_.Name -eq 'VCCC-Minimap' } | Select-Object -First 1
        $was = $script:Trouble
        $r = if ($mm) { Update-MinimapAngle $mm } else { $null }
        if ($r -and -not $r.Angle) {
            # the bake didn't go in: keep the old pick so the window never shows an angle the map doesn't have
            if ($null -ne $before) { [IO.File]::WriteAllText($f, $before, (New-Object Text.UTF8Encoding $false)) } else { Remove-Item -LiteralPath $f -ErrorAction SilentlyContinue }
            Exit-Job
        }
        $script:Trouble = $was -or $script:Trouble   # another bake failing still shows CHECK THE LOG
        Write-Host (L 'gui_angle_set' (ConvertTo-Shown 'angle' $SetAngle))
        Reinstall-Pending (Get-ModList | Where-Object { $_.Name -eq 'VCCC-Minimap' -and $_.State -eq 'broken' })
        Exit-Job
    }
    if ($SetRoads) {
        $SetRoads = ConvertFrom-Shown 'roads' $SetRoads
        if ($RoadWidths -notcontains $SetRoads) { Write-Host "Unknown road width: $SetRoads"; exit 1 }
        $f = Join-Path $cfg.BackupRoot 'roads.json'
        $before = if (Test-Path -LiteralPath $f) { [IO.File]::ReadAllText($f) } else { $null }
        [IO.File]::WriteAllText($f, ([ordered]@{ roads = $SetRoads } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
        $mm = $mods | Where-Object { $_.Name -eq 'VCCC-Minimap' } | Select-Object -First 1
        $was = $script:Trouble
        $r = if ($mm) { Update-MinimapAngle $mm } else { $null }
        if ($r -and -not $r.Roads) {
            # same as the angle: a bake that didn't go in keeps the old pick
            if ($null -ne $before) { [IO.File]::WriteAllText($f, $before, (New-Object Text.UTF8Encoding $false)) } else { Remove-Item -LiteralPath $f -ErrorAction SilentlyContinue }
            Exit-Job
        }
        $script:Trouble = $was -or $script:Trouble
        Write-Host (L 'gui_roads_set' (ConvertTo-Shown 'roads' $SetRoads))
        Reinstall-Pending (Get-ModList | Where-Object { $_.Name -eq 'VCCC-Minimap' -and $_.State -eq 'broken' })
        Exit-Job
    }
    if ($SetMarker) {
        $SetMarker = ConvertFrom-Shown 'marker' $SetMarker
        if ($Markers -notcontains $SetMarker) { Write-Host "Unknown marker: $SetMarker"; exit 1 }
        $f = Join-Path $cfg.BackupRoot 'marker.json'
        $before = if (Test-Path -LiteralPath $f) { [IO.File]::ReadAllText($f) } else { $null }
        [IO.File]::WriteAllText($f, ([ordered]@{ marker = $SetMarker } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
        $mm = $mods | Where-Object { $_.Name -eq 'VCCC-Minimap' } | Select-Object -First 1
        $was = $script:Trouble
        $r = if ($mm) { Update-MinimapAngle $mm } else { $null }
        if ($r -and -not $r.Marker) {
            # same as the angle: a bake that didn't go in keeps the old pick
            if ($null -ne $before) { [IO.File]::WriteAllText($f, $before, (New-Object Text.UTF8Encoding $false)) } else { Remove-Item -LiteralPath $f -ErrorAction SilentlyContinue }
            Exit-Job
        }
        $script:Trouble = $was -or $script:Trouble
        Write-Host (L 'gui_marker_set' (ConvertTo-Shown 'marker' $SetMarker))
        Reinstall-Pending (Get-ModList | Where-Object { $_.Name -eq 'VCCC-Minimap' -and $_.State -eq 'broken' })
        Exit-Job
    }
    if ($SetLayout) {
        $SetLayout = ConvertFrom-Shown 'layout' $SetLayout
        if ($Layouts -notcontains $SetLayout) { Write-Host "Unknown layout: $SetLayout"; exit 1 }
        $f = Join-Path $cfg.BackupRoot 'layout.json'
        $before = if (Test-Path -LiteralPath $f) { [IO.File]::ReadAllText($f) } else { $null }
        [IO.File]::WriteAllText($f, ([ordered]@{ layout = $SetLayout } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
        $mm = $mods | Where-Object { $_.Name -eq 'VCCC-Minimap' } | Select-Object -First 1
        $was = $script:Trouble
        $r = if ($mm) { Update-MinimapAngle $mm } else { $null }
        if ($r -and -not $r.Layout) {
            # same as the angle: a bake that didn't go in keeps the old pick
            if ($null -ne $before) { [IO.File]::WriteAllText($f, $before, (New-Object Text.UTF8Encoding $false)) } else { Remove-Item -LiteralPath $f -ErrorAction SilentlyContinue }
            Exit-Job
        }
        $script:Trouble = $was -or $script:Trouble
        foreach ($m in $mods | Where-Object { (Test-Theme $_) -and -not $_.Retired }) { Update-ThemeLayout $m; [void](Update-TelemetryGlass $m) }
        Write-Host (L 'gui_layout_set' (ConvertTo-Shown 'layout' $SetLayout))
        Reinstall-Pending (Get-ModList | Where-Object { ($_.Name -eq 'VCCC-Minimap' -or (Test-Theme $_)) -and $_.State -eq 'broken' -and -not $_.Retired })
        Exit-Job
    }
    if ($SetWheelspin) {
        $pick = ConvertFrom-Shown 'wheelspin' $SetWheelspin
        if ($Wheelspins -notcontains $pick) { Write-Host "Unknown wheelspin value: $SetWheelspin"; exit 1 }
        $pick = $pick.ToLower()
        $f = Join-Path $cfg.BackupRoot 'wheelspin.json'
        $before = if (Test-Path -LiteralPath $f) { [IO.File]::ReadAllText($f) } else { $null }
        [IO.File]::WriteAllText($f, ([ordered]@{ wheelspin = $pick } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
        $targets = @($mods | Where-Object { (Test-Theme $_) -and -not $_.Retired })
        $ok = $true
        foreach ($m in $targets) { if (-not (Update-Wheelspin $m)) { $ok = $false } }
        if (-not $ok) {
            if ($null -ne $before) { [IO.File]::WriteAllText($f, $before, (New-Object Text.UTF8Encoding $false)) } else { Remove-Item -LiteralPath $f -ErrorAction SilentlyContinue }
            foreach ($m in $targets) { [void](Update-Wheelspin $m) }
            Exit-Job
        }
        Write-Host (L 'gui_wheelspin_set' (ConvertTo-Shown 'wheelspin' $pick))
        Reinstall-Pending (Get-ModList | Where-Object { (Test-Theme $_) -and $_.State -eq 'broken' -and -not $_.Retired })
        Exit-Job
    }
    if ($SetArrowSize) {
        $pick = ConvertFrom-Shown 'arrowsize' $SetArrowSize
        if ($ArrowSizes -notcontains $pick) { Write-Host "Unknown arrow size: $SetArrowSize"; exit 1 }
        $pick = $pick.ToLower()
        $f = Join-Path $cfg.BackupRoot 'arrowsize.json'
        $before = if (Test-Path -LiteralPath $f) { [IO.File]::ReadAllText($f) } else { $null }
        [IO.File]::WriteAllText($f, ([ordered]@{ arrowSize = $pick } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
        $mm = $mods | Where-Object { $_.Name -eq 'VCCC-Minimap' } | Select-Object -First 1
        $was = $script:Trouble
        $r = if ($mm) { Update-MinimapAngle $mm } else { $null }
        if ($r -and -not $r.ArrowSize) {
            if ($null -ne $before) { [IO.File]::WriteAllText($f, $before, (New-Object Text.UTF8Encoding $false)) } else { Remove-Item -LiteralPath $f -ErrorAction SilentlyContinue }
            Exit-Job
        }
        $script:Trouble = $was -or $script:Trouble
        Write-Host (L 'gui_arrowsize_set' (ConvertTo-Shown 'arrowsize' $pick))
        Reinstall-Pending (Get-ModList | Where-Object { $_.Name -eq 'VCCC-Minimap' -and $_.State -eq 'broken' })
        Exit-Job
    }
    if ($SetCompass) {
        $pick = $CompassModes | Where-Object { $_ -eq $SetCompass } | Select-Object -First 1
        if (-not $pick) { Write-Host "Unknown compass value: $SetCompass"; exit 1 }
        $f = Join-Path $cfg.BackupRoot 'compass.json'
        $before = if (Test-Path -LiteralPath $f) { [IO.File]::ReadAllText($f) } else { $null }
        [IO.File]::WriteAllText($f, ([ordered]@{ compass = $pick } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
        $mm = $mods | Where-Object { $_.Name -eq 'VCCC-Minimap' } | Select-Object -First 1
        $was = $script:Trouble
        $r = if ($mm) { Update-MinimapAngle $mm } else { $null }
        if ($r -and -not $r.Compass) {
            # same as the angle: a bake that didn't go in keeps the old pick
            if ($null -ne $before) { [IO.File]::WriteAllText($f, $before, (New-Object Text.UTF8Encoding $false)) } else { Remove-Item -LiteralPath $f -ErrorAction SilentlyContinue }
            Exit-Job
        }
        $script:Trouble = $was -or $script:Trouble
        Write-Host (L 'gui_compass_set' $pick)
        Reinstall-Pending (Get-ModList | Where-Object { $_.Name -eq 'VCCC-Minimap' -and $_.State -eq 'broken' })
        Exit-Job
    }
    if ($SetUiScale) {
        if ($UiScales -notcontains $SetUiScale) { Write-Host "Unknown UI scale: $SetUiScale"; exit 1 }
        $f = Join-Path $cfg.BackupRoot 'uiscale.json'
        $before = if (Test-Path -LiteralPath $f) { [IO.File]::ReadAllText($f) } else { $null }
        [IO.File]::WriteAllText($f, ([ordered]@{ uiScale = $SetUiScale } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
        $targets = @($mods | Where-Object { ((Test-Theme $_) -or $_.Name -eq 'VCCC-Minimap') -and -not $_.Retired })
        $ok = $true
        foreach ($m in $targets) { if (-not (Update-UiScale $m)) { $ok = $false } }
        if (-not $ok) {
            # same as the angle: a bake that didn't go in keeps the old pick (and the old value goes back everywhere)
            if ($null -ne $before) { [IO.File]::WriteAllText($f, $before, (New-Object Text.UTF8Encoding $false)) } else { Remove-Item -LiteralPath $f -ErrorAction SilentlyContinue }
            foreach ($m in $targets) { [void](Update-UiScale $m) }
            Exit-Job
        }
        Write-Host (L 'gui_uiscale_set' $SetUiScale)
        Reinstall-Pending (Get-ModList | Where-Object { ((Test-Theme $_) -or $_.Name -eq 'VCCC-Minimap') -and $_.State -eq 'broken' -and -not $_.Retired })
        Exit-Job
    }
    if ($SetNight) {
        if (-not $SetNight -or -not $NightModes.Contains($SetNight)) { Write-Host "Unknown map mode: $SetNight"; exit 1 }
        $SetNight = $NightModes.Keys | Where-Object { $_ -eq $SetNight } | Select-Object -First 1   # the list's own spelling
        $f = Join-Path $cfg.BackupRoot 'night.json'
        $before = if (Test-Path -LiteralPath $f) { [IO.File]::ReadAllText($f) } else { $null }
        [IO.File]::WriteAllText($f, ([ordered]@{ night = $SetNight } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
        $mm = $mods | Where-Object { $_.Name -eq 'VCCC-Minimap' } | Select-Object -First 1
        $was = $script:Trouble
        $r = if ($mm) { Update-MinimapAngle $mm } else { $null }
        if ($r -and -not $r.Night) {
            # same as the angle: a bake that didn't go in keeps the old pick
            if ($null -ne $before) { [IO.File]::WriteAllText($f, $before, (New-Object Text.UTF8Encoding $false)) } else { Remove-Item -LiteralPath $f -ErrorAction SilentlyContinue }
            Exit-Job
        }
        $script:Trouble = $was -or $script:Trouble
        foreach ($m in $mods | Where-Object { (Test-Theme $_) -and -not $_.Retired }) { [void](Update-TelemetryGlass $m) }
        Write-Host (L 'gui_night_set' $SetNight)
        Reinstall-Pending (Get-ModList | Where-Object { ($_.Name -eq 'VCCC-Minimap' -or (Test-Theme $_)) -and $_.State -eq 'broken' -and -not $_.Retired })
        Exit-Job
    }
    if ($SetScreen) {
        $SetScreen = ConvertFrom-Shown 'screen' $SetScreen
        if (-not $Screens.Contains($SetScreen)) { Write-Host "Unknown screen: $SetScreen"; exit 1 }
        $f = Join-Path $cfg.BackupRoot 'screen.json'
        [IO.File]::WriteAllText($f, ([ordered]@{ screen = $SetScreen } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
        foreach ($m in $mods | Where-Object { ((Test-Theme $_) -or $_.Name -eq 'VCCC-Minimap') -and -not $_.Retired }) { Update-ScreenLayout $m }
        foreach ($m in $mods | Where-Object { $_.Name -eq 'VCCC-Minimap' }) { if ((Get-Compass) -ne 'Off') { [void](Update-MinimapAngle $m) } }   # the compass is centred for the screen
        Write-Host (L 'gui_screen_set' (ConvertTo-Shown 'screen' $SetScreen))
        # the installed theme and minimap pick it up right away when the game is closed (otherwise they show as an update)
        Reinstall-Pending (Get-ModList | Where-Object { ((Test-Theme $_) -or $_.Name -eq 'VCCC-Minimap') -and $_.State -eq 'broken' -and -not $_.Retired })
        Exit-Job
    }
}

Update-LegacyNight @(Get-ModList)   # once per start: an old Map at night value becomes a map mode, re-baked
try {
while ($true) {
    $mods = @(Get-ModList)
    $running = [bool](Get-Process -Name $cfg.GameProcess -ErrorAction SilentlyContinue)
    Write-Host ''
    Write-Banner
    $verFile = Join-Path (Split-Path $PSScriptRoot -Parent) 'VERSION'
    $ver = if (Test-Path -LiteralPath $verFile) { (Get-Content -LiteralPath $verFile -TotalCount 1).Trim() } else { '?' }
    $bld = Get-Build
    Write-Host ('   ' + (L 'tagline') + '  //  ViBECHECK MOD LOADER (VML) v' + $ver + $(if ($bld) { " (build $bld)" })) -ForegroundColor DarkGray
    Write-Host ('   ' + (L 'game_path' $cfg.GamePath)) -ForegroundColor DarkGray
    if ($running) { Write-Host (L 'game_running') -ForegroundColor Yellow }
    Write-Host ''
    $groups = Get-MenuGroups $mods
    Write-ModList $groups $mods
    $brokenCount = @($mods | Where-Object { $_.State -eq 'broken' -and -not $_.Retired }).Count
    Write-Host ''
    Write-Host ('  ' + (L 'legend_number'))
    Write-Host ('  ' + (L 'legend_list'))
    Write-Host ('  ' + (L 'legend_all'))
    Write-Host ('  ' + (L 'legend_profiles'))
    $lt = Get-LoadingThemeNow
    if ($lt) { Write-Host ('  ' + (L 'legend_theme' $lt.Name)) -ForegroundColor Magenta }
    if ($brokenCount) { Write-Host ('  ' + (L 'legend_fix' $brokenCount)) -ForegroundColor Cyan }
    $choice = Read-Host (L 'prompt_choice')
    if ($null -eq $choice) { break }   # input ended (piped or closed)
    $choice = $choice.Trim()
    if ($choice -match '^(q|quit|exit)$') { break }

    if ($choice -match '^\d+[A-Za-z]?!?(\s*[,\s]\s*\d+[A-Za-z]?!?)+$') {
        # a list: "1A, 3, 9!" installs each (or switches to it, or repairs it); a ! after one skips its question.
        # A list never removes anything; a mod with options named without a letter means the one in use, else A.
        $seen = @{}
        foreach ($tok in @($choice -split '[,\s]+' | Where-Object { $_ })) {
            $r = Resolve-Pick $tok $groups
            if ($r.Err) { Write-Host "$tok`: $(L $r.Err)" -ForegroundColor Yellow; continue }
            $m = $r.Mod
            if (-not $m) { $m = @($r.Group | Where-Object { $_.State -ne 'available' })[0]; if (-not $m) { $m = $r.Group[0] } }
            if ($m.Retired) { continue }
            if ($seen.ContainsKey($m.Group)) { Write-Host (L 'multi_same_group' $m.Title) -ForegroundColor Yellow; continue }
            $seen[$m.Group] = $true
            Invoke-Pick $m $mods -Yes:$r.Yes
        }
    } elseif ($choice -match '^\d+[A-Za-z]?!?$') {
        $r = Resolve-Pick $choice $groups
        if ($r.Err) { Write-Host (L $r.Err) -ForegroundColor Yellow; continue }
        $m = $r.Mod
        if (-not $m) {
            # a mod with options: ask which one (X removes the one in use)
            $letters = (0..($r.Group.Count - 1) | ForEach-Object { [string][char](65 + $_) }) -join '/'
            $a = "$(Read-Host (L 'pick_option' (Get-Title $r.Group[0].Name) $letters))".Trim()
            if (-not $a) { continue }
            $inUse = @($r.Group | Where-Object { $_.State -ne 'available' })[0]
            if ($a -match '^x$') { if ($inUse) { Invoke-Safely { Remove-One $inUse } }; continue }
            $r2 = Resolve-Pick ("{0}{1}" -f $r.No, $a.TrimEnd('!')) $groups
            if ($r2.Err -or -not $r2.Mod) { Write-Host (L 'no_such_mod') -ForegroundColor Yellow; continue }
            $m = $r2.Mod
        }
        Invoke-Pick $m $mods -Yes:$r.Yes -Toggle:(-not $r.Yes)
    } elseif ($choice -match '^a!?$') {
        $yes = $choice -match '!'
        # skips variants, opt-ins, and anything whose other version is already in
        foreach ($m in $mods | Where-Object { $_.State -eq 'available' -and -not $_.VariantOf -and -not $_.OptIn -and -not $_.Experimental -and -not (Get-InstalledSibling $_ $mods) }) {
            Invoke-Safely { Install-One $m -Yes:$yes }
        }
    } elseif ($choice -match '^f!?$' -and $brokenCount) {
        $yes = $choice -match '!'
        foreach ($m in $mods | Where-Object { $_.State -eq 'broken' -and -not $_.Retired }) { Invoke-Safely { Reinstall-One $m -Yes:$yes } }
    } elseif ($choice -match '^t$') {
        Invoke-Safely { Step-LoadingTheme $mods }
    } elseif ($choice -match '^p\s*(\d+!?)?$') {
        $pk = $Matches[1]
        Invoke-Safely { Select-Profile $mods $pk }
    } elseif ($choice -match '^k!?$') {
        $kg = Get-Profiles | Where-Object name -eq 'known-good' | Select-Object -First 1
        if ($kg) { Invoke-Safely { Invoke-Profile $kg $mods -Yes:($choice -match '!') } }
        else { Write-Host (L 'no_known_good') -ForegroundColor Yellow }
    } elseif ($choice -match '^u$') {
        Invoke-Safely {
            if (Confirm-YesNo (L 'ask_remove_all')) {
                & "$PSScriptRoot\Restore-Vanilla.ps1" -All @cfgArgs | ForEach-Object { "  $_" }
            }
        }
    } else {
        Write-Host (L 'unknown_choice') -ForegroundColor Yellow
    }
}
} finally {
    # hand the console back the way we found it (only touched for non-English)
    if ($prevOutputEncoding) { try { [Console]::OutputEncoding = $prevOutputEncoding } catch { } }
}

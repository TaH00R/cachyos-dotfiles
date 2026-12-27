# The ambient terminal: your normal zsh with the ambient prompt and fetch.
export ZDOTDIR=${XDG_CONFIG_HOME:-$HOME/.config}/zsh

PERSONAL_FETCH_SHOWN=1    # skip the regular startup fetch
[[ -r $ZDOTDIR/.zshrc ]] && source $ZDOTDIR/.zshrc

# Only this window needs these, not the programs started from it.
unset FONTCONFIG_FILE PERSONAL_FETCH_SHOWN

autoload -Uz add-zsh-hook

_ambient_fetch=$HOME/.config/personal/ambient/terminal/fetch.py
_ambient_pid=$XDG_RUNTIME_DIR/personal-ambient-shell.pid
alias fastfetch=$_ambient_fetch

_ambient_prompt() {
    PROMPT="%F{$_ambient_colors[1]}%~%f %F{$_ambient_colors[2]}>%f "
    RPROMPT=''
}
add-zsh-hook precmd _ambient_prompt

# Counts prompts since the last drawing: more than one means it has moved.
_ambient_prompts=0
_ambient_count() { (( ++_ambient_prompts )) }
add-zsh-hook precmd _ambient_count

_ambient_draw() {
    _ambient_colors=($($_ambient_fetch --prompt))
    _ambient_prompt
    printf '\e[H\e[2J\e[3J'
    print -P "%F{$_ambient_colors[1]}~%f %F{$_ambient_colors[2]}>%f fastfetch"
    $_ambient_fetch --draw
}

# Until the first command the screen is ours: redraw it on resize, and update
# the changed lines in place when fetch.py --refresh signals.
_ambient_redraw() {
    [[ -n $_ambient_idle ]] || return 0
    zle >/dev/null 2>&1 || return 0
    [[ -z $BUFFER ]] || return 0
    zle -I
    _ambient_draw
    _ambient_prompts=1
    print    # reset-prompt takes one line back
    zle reset-prompt
}
TRAPWINCH() { _ambient_redraw; return 0 }
_ambient_update() {
    [[ -n $_ambient_idle ]] || return 0
    if (( _ambient_prompts <= 1 )); then
        $_ambient_fetch --update 2>/dev/null && return 0
    fi
    _ambient_redraw
}
TRAPUSR1() { _ambient_update; return 0 }

_ambient_finish() {
    _ambient_idle=
    [[ -r $_ambient_pid && $(<$_ambient_pid) == $$ ]] && command rm -f $_ambient_pid
    add-zsh-hook -d precmd _ambient_count
    add-zsh-hook -d preexec _ambient_finish
}
add-zsh-hook preexec _ambient_finish

cd ~
_ambient_idle=1
_ambient_draw
print $$ >| $_ambient_pid

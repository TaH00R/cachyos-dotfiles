export JAVA_HOME="/usr/lib/jvm/java-21-openjdk"
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export FLUTTER_HOME="$HOME/SDKs/flutter"

typeset -U path PATH

path=(
    "$FLUTTER_HOME/bin"
    "$JAVA_HOME/bin"
    "$ANDROID_HOME/platform-tools"
    "$ANDROID_HOME/cmdline-tools/latest/bin"
    "$ANDROID_HOME/emulator"
    "$HOME/.config/personal/scripts"
    "$HOME/.local/share/JetBrains/Toolbox/scripts"
    $path
)

export PATH

alias sidebar="$HOME/.config/personal/scripts/sidebar"
alias switcher="$HOME/.config/personal/scripts/switcher"
alias notifications="$HOME/.config/personal/scripts/notifications"

angrybirds() {
    (
        export WINEPREFIX="$HOME/.local/share/wineprefixes/angrybirds"
        cd "$WINEPREFIX/drive_c/Program Files (x86)/Rovio Entertainment Ltd/Angry Birds" &&
        WINEDEBUG=-all wine AngryBirds.exe
    )
}

unalias fastfetch 2>/dev/null
alias fastfetch="$HOME/.config/personal/scripts/fetch"

if [[ -o interactive && -t 1 && "$TERM" == "xterm-kitty" && -z "${PERSONAL_FETCH_SHOWN:-}" ]]; then
    autoload -Uz add-zsh-hook

    typeset -g PERSONAL_FETCH_SHOWN=1
    typeset -gi PERSONAL_FETCH_ACTIVE=1
    typeset -gi PERSONAL_FETCH_COLUMNS=$COLUMNS
    typeset -gi PERSONAL_FETCH_LINES=$LINES

    "$HOME/.config/personal/scripts/fetch"

    _personal_fetch_finish() {
        PERSONAL_FETCH_ACTIVE=0
        add-zsh-hook -d preexec _personal_fetch_finish
    }

    TRAPWINCH() {
        if (( PERSONAL_FETCH_ACTIVE )) &&
           (( COLUMNS != PERSONAL_FETCH_COLUMNS || LINES != PERSONAL_FETCH_LINES )); then

            if zle >/dev/null 2>&1; then
                PERSONAL_FETCH_COLUMNS=$COLUMNS
                PERSONAL_FETCH_LINES=$LINES

                zle -I
                printf '\033[H\033[2J'
                "$HOME/.config/personal/scripts/fetch"
                zle reset-prompt
            fi
        fi

        return 0
    }

    add-zsh-hook preexec _personal_fetch_finish
fi
# opencode
export PATH=$HOME/.opencode/bin:$PATH

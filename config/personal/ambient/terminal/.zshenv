# The usual shell, then this folder's .zshrc on top of it.
_ambient_zdotdir=$ZDOTDIR
ZDOTDIR=${XDG_CONFIG_HOME:-$HOME/.config}/zsh
[[ -r $ZDOTDIR/.zshenv ]] && source $ZDOTDIR/.zshenv
ZDOTDIR=$_ambient_zdotdir
unset _ambient_zdotdir

#!/bin/bash

CONFIG_FILE=".config"
ENABLE_DEBUG_OPTIONS=(
    "CONFIG_DEBUG_INFO"
    "CONFIG_DEBUG_INFO_DWARF4"
)

DISABLE_DEBUG_OPTIONS=(
    "CONFIG_DEBUG_INFO_NONE"
)

set_kernel_option() {
    local option=$1
    local value=$2
    local pattern="^# $option is not set"
    local pattern_active="^$option="

    if grep -q "$pattern_active" "$CONFIG_FILE"; then
        sed -i "s/$pattern_active.*/$option=$value/" "$CONFIG_FILE"
    elif [[ "$value" == "y" ]] && grep -q "$pattern" "$CONFIG_FILE"; then
        sed -i "s/$pattern/$option=$value/" "$CONFIG_FILE"
    elif [[ "$value" == "n" ]]; then
        return
    else
        echo "$option=$value" >> "$CONFIG_FILE"
    fi
}

for option in "${ENABLE_DEBUG_OPTIONS[@]}"; do
    set_kernel_option "$option" "y"
done

for option in "${DISABLE_DEBUG_OPTIONS[@]}"; do
    set_kernel_option "$option" "n"
done

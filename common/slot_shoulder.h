/* L/R jump by first letter. Select on its own toggles a favourite when let go,
   so that Select held with L/R can switch system either way. A Select already
   held on arrival (the in-game return shortcut) does nothing. The frontend
   provides Slot_ChangeShelf and Slot_FavouriteKey. */
static unsigned Slot_Initial(unsigned index)
{
    unsigned char c=(unsigned char)Slot_GameFilename(index)[0]; /* anything but a letter is one group */
    if(c>='a' && c<='z') c-=32;
    return c>='A' && c<='Z'?c:'#';
}
static unsigned Slot_LetterStart(unsigned index)
{
    unsigned letter=Slot_Initial(index);
    while(index && Slot_Initial(index-1)==letter) index--;
    return index;
}
static void Slot_JumpLetter(int direction)
{
    unsigned index=slot_index[slot_platform],next=index;
    if(slot_count<2) return;
    if(direction>0) {
        while(++next<slot_count && Slot_Initial(next)==Slot_Initial(index)) {}
        if(next>=slot_count) next=0;
    } else {
        next=Slot_LetterStart(index);
        if(next==index) next=Slot_LetterStart(index?index-1:slot_count-1);
    }
    if(next==index) return;
    slot_index[slot_platform]=next; slot_config_dirty=1; Slot_ReadTitle();
    UIAudio_PlaySfx(UI_SFX_MOVE); Slot_ResetCache(); Slot_FillCache();
}
static unsigned slot_select_up,slot_select_alone;
/* 0: nothing to do. 1: redraw the shelf. 3: redraw, and the system changed. */
static unsigned Slot_ShoulderKeys(unsigned down,unsigned held)
{
    unsigned select=held&KEY_SELECT;
    int direction=down&KEY_L?-1:1;
    if(slot_select_up && down&KEY_SELECT) slot_select_alone=1;
    slot_select_up=!select;
    if(down&(KEY_L|KEY_R)) {
        slot_toast=0; Slot_CancelArt(); Slot_ClearNav();
        if(select) { slot_select_alone=0; return Slot_ChangeShelf(direction)?3:1; }
        Slot_JumpLetter(direction); return 1;
    }
    if(slot_select_alone && !select) {
        slot_select_alone=0;
        if(!slot_count) return 0;
        Slot_FavouriteKey(); return 1;
    }
    return 0;
}

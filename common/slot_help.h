/* What each setting does, written once: the bottom row of the settings menu
   scrolls it and the Help screen lists it. Keyed by the setting's label. */
static const char *Slot_SettingText(const char *label)
{
    static const char *const text[][2]={
        {"Appearance","The look of the shelf: Wood, Dark, Light or your own theme."},
        {"Skeuomorphic","On: realistic cartridge art. Off: flat art."},
        {"Animation","The cartridge sliding in and out as games start and end."},
        {"Wrap carousel","Carry on from the last game round to the first."},
        {"UI sounds","Sounds for moving, choosing and starting games."},
        {"Boot mode","Addons: GBA games start with the in-game features. Clean: without them."},
        {"Hold to return","Hold the return button in a game to come back to the shelf."},
        {"Save states","Lets the in-game menu save and load states."},
        {"Sleep patch","Patches GBA games so they can be put to sleep."},
        {"Remember shelf","Come back to the system and game you were last on."},
        {"Start shelf","The shelf shown at power on. Press A to pin or unpin the one you are on."},
        {"Show clock","Shows the time in the corner of the shelf."},
        {"Font","Thin or Chunky lettering."},
        {"Show titles","Shows the game's name under its cartridge."},
        {"Set date and time","Sets the cartridge's clock."},
        {"Cartridge settings","LED and kernel options from the original firmware."},
        {"In-game hotkeys","The buttons that return to the shelf or open the in-game menu."},
        {"EverDrive menu","Opens the EverDrive's own file browser."},
        {"Help","The controls, and what each setting does."},
        {"About","Version and credits."}};
    unsigned i;
    for(i=0;i<sizeof(text)/sizeof(*text);i++)if(!strcmp(label,text[i][0]))return text[i][1];
    return 0;
}
/* Bottom row of the settings panel. */
#define SLOT_HELP_Y 129
#define SLOT_HELP_LEFT 26
#define SLOT_HELP_WIDTH 188
static const char *slot_help_label;
static unsigned slot_help_start,slot_help_offset;
static uint16_t slot_help_edges[12][240-SLOT_HELP_WIDTH] EWRAM_BSS;
static unsigned Slot_HelpScroll(const char *text)
{
    int over=(int)strlen(text)*6-SLOT_HELP_WIDTH;unsigned time,travel;
    if(over<=0)return 0;
    travel=2*(unsigned)over;time=(slot_vblanks-slot_help_start)%(travel+120);
    if(time<60)return 0;
    return time-60<travel?(time-60)/2:(unsigned)over;
}
static void Slot_HelpRow(const char *label)
{
    const char *text=Slot_SettingText(label);
    unsigned font=slot_chunky_font,y,right=SLOT_HELP_LEFT+SLOT_HELP_WIDTH;int x;
    if(label!=slot_help_label){slot_help_label=label;slot_help_start=slot_vblanks;}
    if(!text)return;
    slot_help_offset=Slot_HelpScroll(text);
    /* Keep what is beside the row, so the scrolling text can be trimmed to it. */
    for(y=0;y<12;y++){
        uint16_t *row=slot_frame+(SLOT_HELP_Y+y)*240;
        memcpy(slot_help_edges[y],row,SLOT_HELP_LEFT*2);
        memcpy(slot_help_edges[y]+SLOT_HELP_LEFT,row+right,(240-right)*2);
    }
    Slot_Rect(SLOT_HELP_LEFT,SLOT_HELP_Y,SLOT_HELP_WIDTH,12,Slot_PanelGround());
    slot_chunky_font=0;slot_scrolling_text=1;
    x=(int)strlen(text)*6;
    x=x<=SLOT_HELP_WIDTH?120-x/2:SLOT_HELP_LEFT-(int)slot_help_offset;
    Slot_Text(text,x,SLOT_HELP_Y,Slot_PanelInk());
    slot_chunky_font=font;slot_scrolling_text=0;
    for(y=0;y<12;y++){
        uint16_t *row=slot_frame+(SLOT_HELP_Y+y)*240;
        memcpy(row,slot_help_edges[y],SLOT_HELP_LEFT*2);
        memcpy(row+right,slot_help_edges[y]+SLOT_HELP_LEFT,(240-right)*2);
    }
}
/* Call every frame: redraws only the help row, when it has moved. */
static unsigned Slot_HelpMoved(const char *label)
{
    const char *text=Slot_SettingText(label);
    return text && Slot_HelpScroll(text)!=slot_help_offset;
}
/* Draw one page of setting descriptions (none if page is out of range) and
   return how many pages there are. */
static unsigned Slot_HelpSettings(const char *const *labels,unsigned total,unsigned page,unsigned draw)
{
    unsigned i,pages=0,line=0,font=slot_chunky_font,count;
    slot_chunky_font=0;
    if(draw){Slot_Background();Slot_Rect(2,8,236,134,Slot_PanelGround());}
    for(i=0;i<total;i++){
        const char *text=Slot_SettingText(labels[i]),*p;unsigned n=0;
        if(!text || !strcmp(labels[i],"Help") || !strcmp(labels[i],"About"))continue;
        char lines[4][37];
        for(p=text;*p && n<4;n++){
            unsigned length=strlen(p),cut=length;
            if(length>36){cut=36;while(cut && p[cut]!=' ')cut--;if(!cut)cut=36;}
            snprintf(lines[n],sizeof(lines[n]),"%.*s",(int)cut,p);
            p+=cut;while(*p==' ')p++;
        }
        if(line && line+1+n>9){pages++;line=0;}
        if(draw && pages==page){
            int y=25+(int)line*11;
            Slot_Rect(4,y,232,12,Slot_SelectionGround());
            Slot_Text(labels[i],7,y,Slot_SelectionInk());
            for(count=0;count<n;count++)Slot_Text(lines[count],12,y+11*((int)count+1),Slot_PanelInk());
        }
        line+=1+n;
    }
    pages+=line!=0;
    if(draw){
        char heading[32];snprintf(heading,sizeof(heading),"Help - Settings %u/%u",page+1,pages);
        Slot_Centred(heading,11,Slot_PanelInk());
        Slot_Centred("Left/Right: pages   B: back",128,Slot_PanelInk());
        Slot_Clock();
    }
    slot_chunky_font=font;
    return pages;
}

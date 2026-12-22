#ifndef SLOT_SPLIT_H
#define SLOT_SPLIT_H

/* A on a game with other versions: the cartridge lifts and splits into one per
   version, each named. Left/Right chooses, A drops that one in, B closes it. */
#define SLOT_SPLIT_FRAMES 12

/* The version's name across the face of its cartridge, on up to two lines. */
static void Slot_SplitLabel(const char *name,int x,int y,int w,int h,unsigned chosen)
{
    char line[2][20];
    unsigned count=0,columns=(unsigned)(w-8)/6,i;
    const char *text=name;
    if(columns>19)columns=19;
    while(*text && count<2) {
        unsigned length=strlen(text),cut=length;
        if(length>columns) {
            cut=columns;
            while(cut && text[cut]!=' ')cut--;
            if(!cut || count==1)cut=columns;
        }
        snprintf(line[count],sizeof(line[0]),"%.*s",(int)cut,text);
        text+=cut;
        while(*text==' ')text++;
        count++;
    }
    if(*text && count==2){i=strlen(line[1]);if(i>2){line[1][i-1]='.';line[1][i-2]='.';}}
    y+=(h-(int)count*12)/2+h/10;
    Slot_Rect(x+3,y-2,w-6,(int)count*12+3,chosen?SLOT_RGB(36,36,41):SLOT_RGB(92,92,96));
    for(i=0;i<count;i++)
        Slot_Text(line[i],x+w/2-(int)Slot_TextWidth(line[i])/2,y+(int)i*12,chosen?0x7fff:SLOT_RGB(226,226,222));
}

/* open runs from 0 (one cartridge, at rest) to 256 (fully split). */
static void Slot_SplitDraw(const uint16_t *pixels,unsigned platform,unsigned chosen,unsigned open)
{
    const int full_w=(int)slot_widths[platform],full_h=(int)slot_heights[platform];
    const int rest_y=platform==0?116-full_h:126-full_h;
    const unsigned shown=slot_version_count<3?slot_version_count:3;
    const int w=shown==2?(platform==0?106:96):(platform==0?74:72);
    const int h=full_h*w/full_w;
    const int gap=shown==2?10:5;
    const int left=120-((int)shown*w+((int)shown-1)*gap)/2;
    const unsigned font=slot_chunky_font;
    unsigned first=0,pass,i;
    char heading[37];
    if(slot_version_count>shown) {
        first=chosen?chosen-1:0;
        if(first+shown>slot_version_count)first=slot_version_count-shown;
    }
    slot_chunky_font=0;
    Slot_BlankShelf();
    snprintf(heading,sizeof(heading),"%.36s",slot_title);
    Slot_Centred(heading,4,Slot_Ink());
    /* The chosen one last, so it is on top while they overlap. */
    for(pass=0;pass<2;pass++)for(i=first;i<first+shown;i++) {
        int x,y,cw,ch;
        if((i==chosen)!=pass)continue;
        x=left+(int)(i-first)*(w+gap);
        y=(platform==0?70:74)-h/2-(i==chosen?7:0);
        cw=full_w+(w-full_w)*(int)open/256;
        ch=full_h+(h-full_h)*(int)open/256;
        x=(120-full_w/2)+(x-(120-full_w/2))*(int)open/256;
        y=rest_y+(y-rest_y)*(int)open/256;
        Slot_Image(pixels,full_w,full_h,x,y,cw,ch);
        if(open==256)Slot_SplitLabel(slot_version_names[i],x,y,cw,ch,i==chosen);
    }
    if(open==256) {
        snprintf(heading,sizeof(heading),"%u of %u",chosen+1,slot_version_count);
        Slot_Centred(heading,128,Slot_Ink());
        if(first)Slot_Text("<",6,128,Slot_Ink());
        if(first+shown<slot_version_count)Slot_Text(">",228,128,Slot_Ink());
    }
    slot_chunky_font=font;
    slot_redraw_top=0;slot_redraw_bottom=160;
}

static void Slot_SplitMove(const uint16_t *pixels,unsigned platform,unsigned chosen,unsigned opening)
{
    unsigned start=slot_vblanks,frame;
    if(!slot_animations)return;
    do {
        unsigned elapsed=slot_vblanks-start+1;
        frame=elapsed>=SLOT_SPLIT_FRAMES?256:elapsed*256/SLOT_SPLIT_FRAMES;
        Slot_SplitDraw(pixels,platform,chosen,opening?frame:256-frame);
        Slot_Present();UIAudio_Update();
    } while(frame<256);
}

/* 1 to launch, with slot_launch_version set; 0 if the player backed out. */
static unsigned Slot_PickVersion(void)
{
    unsigned index,platform,chosen=0,armed=0,dirty=1,down;
    const uint16_t *pixels;
    SlotCache *cache;
    if(!slot_count)return 0;
    index=slot_index[slot_platform];platform=Slot_GamePlatform(index);
    slot_launch_version=0;
    Slot_CancelArt();
    Slot_ListVersions(index);
    if(slot_version_count<2)return 1;
    Slot_ClearNav();
    cache=Slot_GetCache((int)index);
    pixels=cache?Slot_CachedPixels(cache):Slot_Fallback(platform);
    UIAudio_PlaySfx(UI_SFX_MOVE);
    Slot_SplitMove(pixels,platform,chosen,1);
    while(1) {
        if(dirty){Slot_SplitDraw(pixels,platform,chosen,256);Slot_Present();dirty=0;}
        VBlankIntrWait();UIAudio_Update();scanKeys();down=keysDown();
        if(!armed){if(!keysHeld())armed=1;continue;}
        if(down&KEY_B) {
            UIAudio_PlayBack();
            Slot_SplitMove(pixels,platform,chosen,0);
            slot_old_coverage_safe=0;
            return 0;
        }
        if(down&KEY_A)break;
        if(down&(KEY_LEFT|KEY_RIGHT)) {
            chosen=(chosen+(down&KEY_LEFT?slot_version_count-1:1))%slot_version_count;
            dirty=1;UIAudio_PlaySfx(UI_SFX_MOVE);
        }
    }
    /* Close onto the chosen cartridge; the usual insert carries on from there. */
    Slot_SplitMove(pixels,platform,chosen,0);
    slot_old_coverage_safe=0;
    slot_launch_version=chosen;
    return 1;
}
#endif

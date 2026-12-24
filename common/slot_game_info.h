/* "About this game": a text file from tools/make_about.py, or written by hand:
   SYSTEM/SLOT/ABOUT/<system>/<game>.txt
     Title: Tetris
     Year: 1989
     (any "Name: words" lines, shown in this order)

     The description, after an empty line. */
#define SLOT_INFO_BYTES 4000
#define SLOT_INFO_LINES 9       /* on a page */
#define SLOT_INFO_NAME 13       /* columns before a fact's words */
#define SLOT_INFO_WIDTH 37
/* The text goes where artwork is staged, as no memory is to spare on the Omega DE. No artwork
   is read or drawn while a page is up, and the copies kept there are forgotten afterwards. */
#define slot_info ((char*)SLOT_STAGE)
_Static_assert(SLOT_INFO_BYTES<SLOT_CACHE_STRIDE,"Game info overflows the stage");
static void Slot_InfoPath(char *path,unsigned size)
{
    char stem[100];
    Slot_Stem(slot_index[slot_platform],stem,sizeof(stem));
    snprintf(path,size,SLOT_DIR "/ABOUT/%s/%s.txt",slot_platform_names[Slot_MenuPlatform()],stem);
}
static unsigned Slot_HasInfo(void)
{
    char path[256];
    Slot_InfoPath(path,sizeof(path));
    if(f_open(&gfile,path,FA_READ)!=FR_OK)return 0;
    f_close(&gfile);
    return 1;
}
/* Only what the fonts have: a letter they lack, however many bytes it is, becomes one "?". */
static void Slot_InfoClean(unsigned length)
{
    unsigned i=0,out=0;
    if(length>2 && !memcmp(slot_info,"\xef\xbb\xbf",3))i=3;
    for(;i<length;i++){
        unsigned char c=(unsigned char)slot_info[i];
        if(c=='\r' || (c&0xc0)==0x80)continue;
        slot_info[out++]=c=='\n'?'\n':c=='\t'?' ':c<32 || c>126?'?':(char)c;
    }
    slot_info[out]=0;
}
static unsigned Slot_InfoLoad(void)
{
    char path[256];UINT got=0;unsigned good=0;
    Slot_InfoPath(path,sizeof(path));
    if(f_open(&gfile,path,FA_READ)==FR_OK){
        good=f_read(&gfile,slot_info,SLOT_INFO_BYTES,&got)==FR_OK && got;
        f_close(&gfile);
    }
    Slot_InfoClean(good?got:0);
    return slot_info[0]!=0;
}
/* How much of the text from p fits in width columns, broken at a space, up to stop. */
static unsigned Slot_InfoFit(const char *p,const char *stop,unsigned width)
{
    unsigned length=(unsigned)(stop-p),cut=width;
    if(length<=width)return length;
    while(cut && p[cut]!=' ')cut--;
    return cut?cut:width;
}
/* Draws page `page` of what is loaded, if draw is set; returns how many pages it has. */
static unsigned Slot_InfoPage(unsigned page,unsigned draw,unsigned pages)
{
    const char *p=slot_info,*title=0;unsigned title_length=0,line=0,facts=1,font=slot_chunky_font;
    char words[SLOT_INFO_WIDTH+1];
    slot_chunky_font=0;
    if(draw){Slot_Background();Slot_Rect(2,8,236,134,Slot_PanelGround());}
    while(*p){
        const char *stop=strchr(p,'\n'),*colon;unsigned column=0,first=1;
        if(!stop)stop=p+strlen(p);
        if(facts){
            colon=(const char*)memchr(p,':',stop-p);
            if(p==stop){facts=0;p+=*p!=0;if(line)line++;continue;}
            if(!colon || colon-p>=SLOT_INFO_NAME)facts=0; /* the description, with no empty line first */
            else{
                const char *value=colon+1;
                while(value<stop && *value==' ')value++;
                if(colon-p==5 && !strncasecmp(p,"Title",5)){
                    title=value;title_length=(unsigned)(stop-value);p=stop+(*stop!=0);continue;
                }
                if(draw && line/SLOT_INFO_LINES==page){
                    snprintf(words,sizeof(words),"%.*s",(int)(colon-p),p);
                    Slot_Text(words,7,25+(int)(line%SLOT_INFO_LINES)*11,Slot_PanelInk());
                }
                p=value;column=SLOT_INFO_NAME;
            }
        }
        /* a page does not start with an empty line */
        if(!facts && p==stop && !(line%SLOT_INFO_LINES)){p+=*p!=0;continue;}
        while(first || p<stop){
            unsigned length=Slot_InfoFit(p,stop,SLOT_INFO_WIDTH-column);
            if(draw && line/SLOT_INFO_LINES==page){
                snprintf(words,sizeof(words),"%.*s",(int)length,p);
                Slot_Text(words,7+(int)column*6,25+(int)(line%SLOT_INFO_LINES)*11,Slot_PanelInk());
            }
            p+=length;line++;first=0;
            while(p<stop && *p==' ')p++;
        }
        p=stop+(*stop!=0);
    }
    if(draw){
        char foot[40];
        Slot_Rect(4,10,232,12,Slot_SelectionGround());
        if(title_length>SLOT_INFO_WIDTH)title_length=SLOT_INFO_WIDTH;
        snprintf(words,sizeof(words),"%.*s",title?(int)title_length:15,title?title:"About this game");
        Slot_Centred(words,10,Slot_SelectionInk());
        if(pages>1)snprintf(foot,sizeof(foot),"%u/%u   Left/Right: pages   B: back",page+1,pages);
        else snprintf(foot,sizeof(foot),"B: back");
        Slot_Centred(foot,128,Slot_PanelInk());
        Slot_Clock();
    }
    slot_chunky_font=font;
    return line?(line+SLOT_INFO_LINES-1)/SLOT_INFO_LINES:1;
}
static void Slot_ReadInfo(void)
{
    unsigned armed=0,page=0,dirty=1,pages;
    Slot_InvalidateFast();
    if(!Slot_InfoLoad()){Slot_Message("Game info could not be read","B: return");wait_btn();return;}
    pages=Slot_InfoPage(0,0,0);
    while(1){
        unsigned down;
        if(dirty){Slot_InfoPage(page,1,pages);slot_redraw_top=0;slot_redraw_bottom=160;Slot_Present();dirty=0;}
        VBlankIntrWait();UIAudio_Update();scanKeys();down=keysDown();
        if(Slot_DialogCanClose(&armed,keysHeld(),down)){UIAudio_PlayBack();return;}
        if(armed && pages>1 && (down&(KEY_LEFT|KEY_RIGHT))){
            page=(page+(down&KEY_LEFT?pages-1:1))%pages;dirty=1;UIAudio_PlaySfx(UI_SFX_MOVE);
        }
    }
}

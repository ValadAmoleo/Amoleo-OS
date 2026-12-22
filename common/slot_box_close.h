/* One face of the box, flat and large, so the small print can be read. Made by
   tools/make_box_art.py: SYSTEM/SLOT/BOXES/<system>/<game>.big
     bytes 0..511  "SBD1", faces mask (bits as in the .box), 3 zero, then six
                   entries of width (16 bits), height (16), offset (32)
     each face, on a 512 byte boundary: 256 colours (BGR555), then width x
     height texels row by row. Width is a multiple of 4; colour 0 surrounds.
   A face is bigger than memory, so only the rows near the screen are held, in
   a ring: scrolling reads just the rows that come into view. */
#define BIG_HEADER 512
#define BIG_MAX 480
#define BIG_RING BOX_FILE_LIMIT
typedef struct {
    int width,height,rows;      /* rows: how many the ring holds */
    int low,high;               /* image rows held: low..high-1 */
    unsigned pixels;            /* file offset of row 0 */
    FIL *file;
} BoxBig;

static unsigned Big_Faces(const unsigned char *header,unsigned got)
{
    if(got<8 || memcmp(header,"SBD1",4)) return 0;
    return header[4]&63;
}
static unsigned Big_Open(BoxBig *big,FIL *file,int face)
{
    unsigned char head[56];
    const unsigned char *entry=head+8+face*8;
    unsigned offset,size;UINT got=0;
    if(f_lseek(file,0)!=FR_OK || f_read(file,head,sizeof(head),&got)!=FR_OK || got!=sizeof(head)) return 0;
    if(!(Big_Faces(head,got)&(1<<face))) return 0;
    big->width=entry[0]|entry[1]<<8;
    big->height=entry[2]|entry[3]<<8;
    offset=entry[4]|entry[5]<<8|entry[6]<<16|(unsigned)entry[7]<<24;
    size=f_size(file);
    if(big->width<4 || big->width>BIG_MAX || (big->width&3) || big->height<2 ||
       big->height>BIG_MAX || (offset&511) || offset<BIG_HEADER || offset>size ||
       size-offset<512u+(unsigned)big->width*big->height) return 0;
    big->file=file; big->pixels=offset+512; big->low=big->high=0;
    big->rows=BIG_RING/big->width;
    if(big->rows>big->height) big->rows=big->height;
    return f_lseek(file,offset)==FR_OK && f_read(file,box_palette,512,&got)==FR_OK && got==512;
}
static unsigned Big_Read(BoxBig *big,int row,int count)
{
    while(count>0) {
        int slot=row%big->rows,run=big->rows-slot;
        unsigned bytes;UINT got=0;
        if(run>count) run=count;
        bytes=(unsigned)run*big->width;
        if(f_lseek(big->file,big->pixels+(unsigned)row*big->width)!=FR_OK ||
           f_read(big->file,pReadCache+slot*big->width,bytes,&got)!=FR_OK || got!=bytes) return 0;
        row+=run; count-=run;
    }
    return 1;
}
/* Makes rows top..top+count-1 present, reading as little as it can. */
static unsigned Big_Hold(BoxBig *big,int top,int count)
{
    int end=top+count;
    if(top>big->high || end<big->low) big->low=big->high=top;
    if(end>big->high) {
        if(!Big_Read(big,big->high,end-big->high)) return 0;
        big->high=end;
        if(big->high-big->low>big->rows) big->low=big->high-big->rows;
    }
    if(top<big->low) {
        if(!Big_Read(big,top,big->low-top)) return 0;
        big->low=top;
        if(big->high-big->low>big->rows) big->high=big->low+big->rows;
    }
    return 1;
}
static unsigned Big_Draw(BoxBig *big,uint16_t *page,int ox,int oy)
{
    uint32_t line[60];
    unsigned char *pixels=(unsigned char*)line;
    int wide=big->width<240?big->width:240,tall=big->height<160?big->height:160;
    int left=(240-wide)/2,top=(160-tall)/2,y,i;
    if(!Big_Hold(big,oy,tall)) return 0;
    for(y=0;y<160;y++,page+=120) {
        for(i=0;i<60;i++) line[i]=0;
        if(y>=top && y<top+tall)
            memcpy(pixels+left,pReadCache+((oy+y-top)%big->rows)*big->width+ox,wide);
        for(i=0;i<60;i++) ((uint32_t*)page)[i]=line[i];
    }
    return 1;
}
/* D-pad scrolls; B or L goes back to the box. Returns 0 if it could not read. */
static unsigned Box_CloseUp(FIL *file,int face)
{
    BoxBig big;
    int ox,oy,most_x,most_y,drawn=0,armed=0;
    unsigned page=box_shown_page;
    Box_Blank();
    if(!Big_Open(&big,file,face)) return 0;
    most_x=big.width>240?big.width-240:0;
    most_y=big.height>160?big.height-160:0;
    ox=(most_x/2)&~3; oy=(most_y/2)&~1;
    while(1) {
        if(!drawn) {
            page^=1;
            if(!Big_Draw(&big,BOX_PAGE(page),ox,oy)) return 0;
            VBlankIntrWait();
            Box_Show(page);box_shown_page=page;
            drawn=1;
        } else VBlankIntrWait();
        UIAudio_Update(); scanKeys();
        {
            unsigned down=keysDown(),held=keysHeld();
            int x=ox,y=oy;
            if(!armed){armed=!held;continue;}
            if(down&(KEY_B|KEY_L)){UIAudio_PlayBack();break;}
            if(held&KEY_LEFT) x-=4;
            if(held&KEY_RIGHT) x+=4;
            if(held&KEY_UP) y-=4;
            if(held&KEY_DOWN) y+=4;
            if(x<0) x=0;
            if(x>most_x) x=most_x&~3;
            if(y<0) y=0;
            if(y>most_y) y=most_y;
            if(x!=ox || y!=oy){ox=x;oy=y;drawn=0;}
        }
    }
    Box_Blank();
    return 1;
}

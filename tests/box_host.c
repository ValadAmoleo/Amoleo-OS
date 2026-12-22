/* "View box art": file checks, projection and the menu row. Built on the
   frontend harness:  gcc -Itests -Icommon tests/box_host.c
   Run with a mock card directory and, optionally, a real .box file to render. */
#define main frontend_main
#include "frontend_host.c"
#undef main

static uint16_t view_palette[256];
static int view_zoom=256,view_x,view_y;
static void save_view(const char *name)
{
    char path[1400];unsigned i;FILE *f;const uint16_t *page=box_pages[box_shown];
    snprintf(path,sizeof(path),"%s/../%s.ppm",card_root,name);f=fopen(path,"wb");
    fprintf(f,"P6 240 160 255\n");
    for(i=0;i<240*160;i++){
        unsigned p=view_palette[(page[i/2]>>(i&1?8:0))&255];
        fputc((p&31)*255/31,f);fputc(((p>>5)&31)*255/31,f);fputc(((p>>10)&31)*255/31,f);
    }
    fclose(f);
}
static void render(const SlotBox *box,int angle,unsigned *visible_mask,unsigned *columns_used)
{
    int visible[4],x;unsigned i;
    Box_Project(box,angle,view_zoom,view_x,view_y,box_columns,visible);
    Box_Draw(box_pages[box_shown],box_columns);
    Box_Palette(box,angle,0,visible,view_palette);
    *visible_mask=0;*columns_used=0;
    for(i=0;i<4;i++)if(visible[i])*visible_mask|=1<<i;
    for(x=0;x<240;x++)if(box_columns[x].bottom>box_columns[x].top){
        const BoxColumn *c=&box_columns[x];
        (*columns_used)++;
        CHECK(c->top>=0 && c->bottom<=BOX_ROWS);
        /* the last texel read stays inside the column */
        if(c->texels)CHECK(c->v>=0 && (c->v+c->step*(c->bottom-c->top-1))>>16 < box->height);
    }
}
static unsigned tilted(const SlotBox *box,int angle,int pitch,int zoom)
{
    int visible[6];unsigned n,count,mask=0;
    count=Box_Shapes(box,angle,pitch,zoom,0,0,box_shapes,visible);
    Box_Solid(box_pages[box_shown],box_shapes,count);
    Box_Palette(box,angle,pitch,visible,view_palette);
    for(n=0;n<6;n++)if(visible[n])mask|=1<<n;
    return mask;
}
/* A box file with each face one flat index, so faces can be told apart. */
static unsigned fake(unsigned char *out,int width,int height,int depth,unsigned mask)
{
    unsigned i,at=16,n;
    memset(out,0,16);memcpy(out,"SBX1",4);out[4]=width;out[5]=height;out[6]=depth;out[7]=mask;
    for(i=0;i<4;i++){
        if(!(mask&(1<<i)))continue;
        n=(i&1?depth:width)*height;n+=n&1;
        memset(out+at,0,BOX_COLOURS*2);((uint16_t*)(out+at))[0]=0x1f<<(i%3*5);at+=BOX_COLOURS*2;
        memset(out+at,i&1?128:16,n);at+=n;
    }
    return at;
}
int main(int argc,char **argv)
{
    static unsigned char data[BOX_FILE_LIMIT];
    SlotBox box;unsigned size,mask,used,i;int angle;void *memory;
    if(argc<2)return 2;snprintf(card_root,sizeof(card_root),"%s",argv[1]);
    memory=VirtualAlloc((void*)SLOT_CACHE_BASE,0x30000,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);
    if(memory!=(void*)SLOT_CACHE_BASE)return 2;

    size=fake(data,128,128,23,15);
    CHECK(Box_Parse(&box,data,size) && box.width==128 && box.depth==23);
    CHECK(!Box_Parse(&box,data,size-2));       /* truncated */
    CHECK(!Box_Parse(&box,data,10));
    data[0]='X';CHECK(!Box_Parse(&box,data,size));data[0]='S';
    data[5]=193;CHECK(!Box_Parse(&box,data,size));data[5]=128;
    CHECK(Box_Parse(&box,data,size));

    render(&box,0,&mask,&used);CHECK(mask==1);            /* front only */
    CHECK(used>=110 && used<=130);
    CHECK(box_columns[120].bottom-box_columns[120].top==116);
    render(&box,64,&mask,&used);CHECK(mask==(1|8));       /* Right shows the spine */
    render(&box,128,&mask,&used);CHECK(mask==8);
    render(&box,256,&mask,&used);CHECK(mask==4);          /* back */
    render(&box,384,&mask,&used);CHECK(mask==2);
    for(angle=0;angle<BOX_TURN;angle++){
        render(&box,angle,&mask,&used);
        CHECK(mask && used>10);
        CHECK(!((mask&1)&&(mask&4)) && !((mask&2)&&(mask&8)));
    }
    /* A landscape box, the largest allowed, stays on screen at every angle. */
    size=fake(data,160,100,64,15);CHECK(Box_Parse(&box,data,size));
    for(angle=0;angle<BOX_TURN;angle+=3){render(&box,angle,&mask,&used);CHECK(used<240);}
    /* Zoomed right in and pushed to a corner, the largest box stays in bounds. */
    size=fake(data,192,192,64,15);CHECK(Box_Parse(&box,data,size));
    view_zoom=BOX_ZOOM_MAX;view_x=116*(BOX_ZOOM_MAX-256)/512;view_y=-view_x;
    for(angle=0;angle<BOX_TURN;angle+=5){
        render(&box,angle,&mask,&used);CHECK(mask && used>10);
        for(i=0;i<240;i++)CHECK(box_columns[i].bottom-box_columns[i].top<=BOX_ROWS);
    }
    view_x=view_y=0;render(&box,0,&mask,&used);
    CHECK(used==240 && box_columns[120].top==0 && box_columns[120].bottom==BOX_ROWS);
    view_zoom=256;
    /* A side with no scan stays without one. */
    size=fake(data,128,128,23,13);CHECK(Box_Parse(&box,data,size) && !box.face[1]);
    /* A top scan: three runs of 80 colours, shown when tilted to look down. */
    {
        unsigned at=16,face,n,c;
        memset(data,0,16);memcpy(data,"SBX1",4);data[4]=data[5]=192;data[6]=35;data[7]=31;data[8]=80;
        for(face=0;face<5;face++){
            n=(face==1||face==3?35:192)*(face==4?35:192);n+=n&1;
            for(c=0;c<80;c++)((uint16_t*)(data+at))[c]=face==4?0x3e0:0x1f;at+=160;
            memset(data+at,16+80*(face==4?2:face&1),n);at+=n;
        }
        CHECK(Box_Parse(&box,data,at) && box.face[4] && at<BOX_FILE_LIMIT);
        CHECK(!Box_Parse(&box,data,at-2));
        data[8]=112;CHECK(!Box_Parse(&box,data,at));data[8]=80;CHECK(Box_Parse(&box,data,at));
        CHECK(tilted(&box,0,384,256)==16);
        CHECK(box_shapes[0].texels==box.face[4]);
        CHECK(((box_pages[box_shown][(72*240+120)/2])&255)==176);
        CHECK((view_palette[176]>>5&31)>0 && !(view_palette[176]&31));
    }
    /* Tilting: Up shows the bottom, Down the top, never both or two opposites. */
    size=fake(data,192,192,35,15);CHECK(Box_Parse(&box,data,size));
    CHECK(tilted(&box,0,128,256)==32);CHECK(tilted(&box,0,384,256)==16);
    CHECK(tilted(&box,0,40,256)==(1|32));CHECK(tilted(&box,0,256,256)==4);
    for(angle=0;angle<BOX_TURN;angle+=7){
        int p;
        for(p=1;p<BOX_TURN;p+=11){
            unsigned seen=tilted(&box,angle,p,p&1?BOX_ZOOM_MAX:256);
            CHECK(seen && !((seen&5)==5) && !((seen&10)==10) && !((seen&48)==48));
        }
    }
    /* Barely tilted, it looks as it does upright. */
    {
        static uint16_t upright[120*160];unsigned different=0;
        render(&box,48,&mask,&used);memcpy(upright,box_pages[box_shown],sizeof(upright));
        tilted(&box,48,0,256);
        for(i=0;i<240*BOX_ROWS;i++){
            unsigned a=(upright[i/2]>>(i&1?8:0))&255,b=(box_pages[box_shown][i/2]>>(i&1?8:0))&255;
            different+=a!=b;
        }
        CHECK(different<600);
    }
    /* Front only: the other faces draw as plain panels. */
    size=fake(data,128,128,23,1);CHECK(Box_Parse(&box,data,size) && !box.face[2]);
    render(&box,256,&mask,&used);CHECK(mask==4 && !box_columns[120].texels);
    CHECK((box_pages[box_shown][(72*240+120)/2]&255)==BOX_FIRST);

    /* The menu row appears only with a box file, opens the viewer and comes back. */
    slot_frame=(uint16_t*)pReadCache;f_mkdir("/SYSTEM");f_mkdir(SLOT_DIR);f_mkdir("/Games");
    f_mkdir("/Games/GBC");put_file("/Games/GBC/Boxed.gbc","ROM",3);
    slot_animations=0;slot_platform=2;Slot_Scan();
    CHECK(!Slot_HasBox());box_frames=0;events(0,KEY_A,KEY_B,0,0);Slot_CartBack();
    CHECK(!box_frames && mock_event==0); /* GBC with no versions or box: no menu */
    f_mkdir(SLOT_DIR "/BOXES");f_mkdir(SLOT_DIR "/BOXES/GBC");
    size=fake(data,128,128,23,13);put_file(SLOT_DIR "/BOXES/GBC/Boxed.box",data,size);
    CHECK(Slot_HasBox());
    memset(mock_keys,0,sizeof(mock_keys));mock_event=0;
    mock_keys[1]=KEY_A;                       /* menu: A on the only row */
    for(i=4;i<60;i++)mock_keys[i]=KEY_RIGHT;  /* viewer: turn */
    mock_keys[62]=KEY_B;mock_keys[66]=KEY_B;  /* leave the viewer, then the menu */
    Slot_CartBack();
    CHECK(box_frames>50);CHECK(mock_event==67);

    /* The menu itself, for a GBA game with a box. */
    f_mkdir("/Games/GBA");put_file("/Games/GBA/Super Mario Advance.gba","ROM",3);
    f_mkdir(SLOT_DIR "/BOXES/GBA");size=fake(data,128,128,23,13);
    put_file(SLOT_DIR "/BOXES/GBA/Super Mario Advance.box",data,size);
    slot_platform=0;Slot_Scan();events(0,KEY_B,0,0,0);Slot_CartBack();
    {
        char path[1400];FILE *f;snprintf(path,sizeof(path),"%s/../box-menu.ppm",card_root);f=fopen(path,"wb");
        fprintf(f,"P6 240 160 255\n");
        for(i=0;i<240*160;i++){unsigned p=slot_frame[i];fputc((p&31)*255/31,f);fputc(((p>>5)&31)*255/31,f);fputc(((p>>10)&31)*255/31,f);}
        fclose(f);
    }

    if(argc>2){
        FILE *f=fopen(argv[2],"rb");CHECK(f!=0);if(!f)return 1;
        size=(unsigned)fread(data,1,sizeof(data),f);fclose(f);
        CHECK(Box_Parse(&box,data,size));
        {
            static const int angles[]={0,40,96,128,192,256,320,384};
            static char name[16];
            for(i=0;i<8;i++){
                render(&box,angles[i],&mask,&used);
                snprintf(name,sizeof(name),"box%u",i);save_view(name);
            }
            tilted(&box,48,40,256);save_view("tilt0");
            tilted(&box,48,448,256);save_view("tilt1");
            tilted(&box,208,56,256);save_view("tilt2");
            tilted(&box,0,128-30,256);save_view("tilt3");
            view_zoom=BOX_ZOOM_MAX;render(&box,0,&mask,&used);save_view("zoom0");
            view_y=-60;render(&box,256,&mask,&used);save_view("zoom1");
            view_zoom=448;view_x=40;view_y=0;render(&box,48,&mask,&used);save_view("zoom2");
            view_zoom=256;view_x=view_y=0;
        }
    }
    printf("Box tests: %u checks, %u failed\n",checks,failed);
    return failed?1:0;
}

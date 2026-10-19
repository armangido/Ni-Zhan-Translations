#!/usr/bin/env python3
"""NZQQ v90: install approved uppercase ALTAR LoadingWord artwork.

Supports an original untouched Altar package OR a verified v89-installed package.
This is a single, standard-library-only, fixed-size local installer.
Does not install Python modules. Requires the client to be closed.

Operations: --apply (install approved image), --restore (restore state before v90),
            or no flag (verify and print a dry-run status).
No packages or original game artwork are embedded; only the approved English
BC3/DXT5 mip compressed using LZO-1X. The image has been decoded from the
embedded payload after encoding to verify texture contents.
"""
import argparse
import base64
import hashlib
import os
from pathlib import Path
import struct
import sys
import tempfile

ORIGINAL_SHA256 = "bc2b9f92e50296a1d7c5fe1aec2046019c8bb1f445a238b0847c5a630063c90e"
V89_SHA256 = "786a72dd92959126447304ec896f0076b70ac4d98f8d348080aa5726deec6351"
ORIGINAL_EXPORT_SHA256 = "6cdb2bbf1b2db7f3a5d4da1ee7c3fa743e8406966cdc718ebbcbba018f9fcacc"
ORIGINAL_CHUNK_SHA256 = "e6df237cf694da7e46a4c5b3678a24e02236e4efbd61d2145929c4a2a352cbb0"
V89_CHUNK_SHA256 = "184db7d2e88697288c9a6663c162d77ed7abd4495cadc4da3b0d00c3d6bbc9e8"
V90_CHUNK_SHA256 = "251913fa760ac02e9042ddf09be04b8c6d6b7ab12cd890b7dad3b70a08e46338"
PACKAGE_SIZE = 511133
EXPORT_START = 457913
EXPORT_SIZE = 17251
CHUNK_OFFSET = 458423
CHUNK_SIZE = 16713
BULK_HEADER_OFFSET = EXPORT_START + 0x1E6
BULK_HEADER_VALUES = (0x9E2A83C1, 131072, 16713, 65536)
BLOCK_VALUES = (16713, 65536)
V90_BACKUP_SUFFIX = ".v90-before"
V89_ORIGINAL_BACKUP_SUFFIX = ".v89-original"

# Approved artwork: 512x128 DXT5, 65,536 bytes expanded, 16,713 bytes LZO.
# Base85 is a source-code container; no files besides the selected UPK are patched.
V90_COMPRESSED_BASE85 = (
    '6aWPPEC2u?emnpL93i%C+qP{REIj}XEq(wE*dT{I10VnZ00000)jj|mI8gTh12$kFKnMT;RaI3L#sEqF|F=B=fe?HF2`T@^9'
    '7&QS{|^Ad7=8gO)qMf{UHij)0SKjl|Nk6G^8a=#37-Qh;8lJBw-gNmf_w)F_*Zot;s87W&-7<Oe*s@V|6C0N4cmYn*g?GwR3'
    'H_-Az>^$04+QN0owqOB%TjdRVX|Fo)=XrEj<8={Q-f!0jRwJ5Z)hER6hJ7AO$}H5CDQIJ^=s#IJ^KLLp=b1FMTH4J$)wwI(-'
    '8hD8B_F9C1@a05CG$0pNWB*bP4p-6=~xya6BteknEpAP4;i0^I>1-2o8XG5rGsExiDMAQt=tAOHXW0Gxa)1^*n0l@tk)5Ptu'
    '~^#cF^1^<EozW08i^#v?G0RI3yJpivPJOB!{fS|_W|M5Tn^FM@1TmcAFR#zO20!+Xa904LcAOTiZQd%Gaej;H5A$=l2y|Wbz'
    'D+0+Ma~2?+=>{eJzkfK!0F)$L4I=#^0t*3ERmM=cT>-=V0RiFw)HdA#0A2xc;wXFoDm(xpKOmt0ssuCvIQ}DPNCSM;384P!)'
    'f}n<OaYJZ6MPQ=R9bI;T@ejY;UL`EToD6Fo|~^=0ele#72&-6|2X+0ZCnR^5ei%j0{=KkLbhB1Tnz#U0IOBiTmb=M+kgaI14'
    'J%Z4SxZ*5(HlZKnSA00n*x%4FiH-0SXHBo&(#Gy#=7$1-t<Q00=6g-`oLR4G<3lAgEWp0Ro>72#Tr*8(sn8mfsHw{`CxB0ji'
    'RagnS)e6+r&~TpI%bECG@5NT1(WZ@s<w04KZ!A^au+0EuG0|D7G-01R9$oGE=JqMs{(*5=&_00<ufRjT4({(e8woSg?X4P$>'
    '?KLh{&kdy!jT>(@G4+MTvKl6kBK%OaDS~WZ+D7+s8ss;dvP>%j1zbFOq{az2yHr@>@{QwjKIL3mMCfyMVDg6h+ojX-4Jpd>S'
    '13P^H3N1YVfL{UsI8U87!kj~X0ZCE;GX|V13aTsBRUF0uAPL;`hr)a#2w)18996arzypvCpD9&TV4WGTAOHXW0DXKQ1stkC4'
    ')DMNh<v>R_4VZis;_jn1dsoUivR#MSfMIB9{~UZ2@U)K0=oBl_f?z;`~d-Z_x>O#JOBl|_qOJcAb@}<d;nO(2v$^F{~Y`?Kj'
    ';Jce4_ztX=#nzqd5FI1dRr2AO>Q9eG}CK02Sirz7w^*UI7)ADSQG0Kp_7B0u3lW07qIXe*(VuNIgCP2U1-D;3>QV0|<XWcvm'
    '=F*8vBA@E2U)3J5*l{grVXPHfw@XAgWA3zjPis*U3KzyJK7|Hesv+tn2)`~U$%F<k;Gd;whppe;TCssJp!Bp^CH0KI(;3M)S'
    'V09|kZ00#d!kOMS812lmIfC;5GrlwUKN!k=`(YAao3zdX`qN>LEpa1!f{{u08E!9;j{Q&;~ge@q)0SHp{D?9}PwY>>|iYGk)'
    'yj%qdR#seC{~YV1KHv}ad<y|XOAilSKMg8;90435Hed{UC%i!g|2PqF00(dZB77<V{C|J^EB^!o3)Luo0Rt&rHv%m@04e<e0'
    'xLZLyFEMr1HAXbAXNY@{RDt5eFc6kKLAx;zziz^;seY83~yaU2?(bl_$dSaQ~#_F)_g?)R#;*QAOHXW0AoBLE<9BP;vC7F+{'
    'u}I+Xeuo1%<(l;>gc_nM`{m{5LAU6$t|ZC%qHfMEZOHHa!5lA$%YK>ME+LD*PV-Sa4uKe9ZyyfDC|q4GE7gKfN4Puszs=9l('
    'D9RaR6lJYWSJI0j-PHeefm1C<pa{51p|1YiO;m3Mrp0k5vAiTw*VTnhm;6_u4JyaEGy_xImcR46<G1G@J-JU{;^d=~?H_r4y'
    'VzWo7uTpI&;US3>r;!^>C`Vf563C-yGF8?@y13q=~Bz)rl0+qGjH~%=vnS6<r6oL>z2<z`|Vk&(E)d46qD*OQfTvS%KD7^uJ'
    'A$BByTqryObsPRGJRJc501F8q348^93E)5~d>vKgRVjP{M&=5&Dm(@Os;aA?D*XX)oc{wr126ys@O&Ezrluw)aX3kmgh`kLf'
    'm|C2-SrRfapK62{>tC~eAxkC+}>|0z8fVC1cWL+C;<RK-!;4fd=m+9V8DP?;y>|6|M$OqIRh_0yZIbdQ$HD;0ek@gR#Z?}fB'
    'ze{VJAE&1stl%kLAz`NPIB@{Q2pnRem$gk0Sga0ti*rRdD_bIPVV!3AGg`yb1-q_c`zX`TP7hJOTrH_bV^|fByk?<^W+3R4T'
    's;04-H2JOxD%0xSJ1Kr6f>19|rk-~azAd;|eja6o{4E67MOd{qb~m(^Dsaf3a;9GoM(NFhBWS|9)b0036Je<3|xVkP}r6(Rg'
    'u0y%LDFHoG30bx>HRx14x6+pZwJQV|Z_x$%&)hPWFIYzF4sVe+GA=Q7sDm?&z4Fj$y{1gXHlt6$W0OIHW@qPg{&U_CCR#f5u'
    '^+W%&5Bhu&0a#K)Yc70vUIAg-DF}829IDU)D1c%pB0N?B?d64q{0jsUr2q&O6%{GJB6{!i0Ra3s{~WsaKR^Kf0k-Z94_H6|1'
    'vtjf^bF7N41C`OcSrZf95@LOd=7rkP*fuPR|Gkc54jKnf?VYR^7{MVD?c111q~{E9Rq;icwVaFn*j#}Vj;X+A%H-i0r`*oT?'
    '-H-{DUX{9}o#Z04V(gxn<BWHv9qxy7vPyU_d}X#-0oFAAI2f0Ryq2z6%fJTqyzw+Uu{VDtsXU0u3b<Dm@-xKma0qUI7<>@JD'
    '<Z0YCS*mkc)on|#0Z6MO*ys_$ZRD}FoGl_`891NFtBsHmze{s#c)Ej<Y9D7*m!IOj?#I=U);1XWieK1h8sB0NZZKLJ`}YY#3'
    'wNCF%o24DjzJRk+e9QP0txs_XdRRQYh$;ti+a<yGm6)OH8diPyF^f>$<1G)FVKfj+R{Rid^OH@Drd?y3^PaYsa2oD!sLBae3'
    'cQGXul_~rS1AFfy0uBZ?d;uXnAnytne^n~H1y~&+|3h@5J`FoQd=~*zX>Dyj{7WDJ0000pygvmT;)Vo>kOK95=LEIoX>rEO_'
    '@0wF=X~)h|5^u90V(`iBR@HSz+fmm00Ra}0s;d8`~d}d_c!+ls;avvJpedHo~r98yc7dC_ezSY{VMzy30zoEU>wG;@Jv7TXM'
    'Mj<AwWO@93ij`I($?F9IA#2sDJ{T{{e-C#pOBuANPE@AP4;)wcP&&{~TD4`IwJ6d=UeSs)|Y+AuRj>1vtjwkN(Jy{9Nq<066'
    'SS>MDF30tta@RdK)Z2giC`$w2%D|2SBy+Wr3|f?WLo0R;i`&sE~fum0$d{(=}m5LQ-JIs6|3c=w>9s#PjH00DxkYGo)t07E%'
    'IUH6R)8v^%dfA$A`{~-YYF$^aI+cJrgCO{&5Apt;85EY#f{SGS%b6n#oJZD`E2n7#&4JUCS@IMcL3Xnk<00_Rg)zxw0Ko0)Q'
    'pCi9N^4?cBygvcF_dpOTJO~52_fe$-11vlU0SYR=|0+KK0Ent9JU}5mNWdaJNc1E;NC*gpHJ6nfIItbqfhIjjRxmwCs!%^k0'
    'D_)Bg~k2}5v4Bt9|Je{xcvOwEd2zPDLg*|c=tX(9~CP6CwxT(;*GF}#7K<9e-Y{FsV9CR#z9^S)s-pyBm+11>htngD19I|eO'
    '+BGJpkG&ybF9w0UXAU@FILEeMe6~0Nh<500000J^UX8aW-IJ#t1AUJdy~Nr6vD3xex*cAOL))0s8#@e>Qv<1$ghZ=BTQ_)hT'
    '~m0B~3+eL%T?-3bjPDEwVVsQ&-<C_Dg1>Hw;iCp-ZJ_x0|I>i_*HJQfB)7(l>)AdSZVBYl{KU8~h1e7pmyf-S%l5G8(8Qd>6'
    's7k&Tb0RY7~{~tH^ybU+rDE$?AA^uycEhv8&y7%7&1u7@~ANKtJ1DJz3n2-5<&jCtGs*2qID13SYs^AahfC?i&K&dJ9A^e$9'
    '2Thy-2?)7>|Ee6SfA>h8AR|0m2r8;#QXDu*5+DEqBfLciC=`{IIL6Aa{K{Yd5I_(LCwzP<JRB?h9|d^#_V%EnYE>yc0PYG?s'
    '`V&707F5)|9|iYNC14*3AwpBxm6r!+a^uYB!3O4T2x#q1M9ElkO)A06#=;T@s+(53n4sR3qT0Ke^vK!;!m40Vh`nf7Xh#7YV'
    's_+KPo(91GVn)`261}JRdMT2qAfh4J-c#s;O2iJpg(s{2c{NltPLMD#ptsK1g)dBs@q2{~UhOC-Z|Nd^`bKQfX-~JU}V@9|7'
    'gXg{A%p5Uno$ANB4EEB;<8{RDyyLUkxS3j+1-DmptS{XexO{67Va;u)ANPyYXWDFMNKUDYc5L?QV@B`Q4x{0$d(Exij``~d|'
    'x_i)VsAP7n-d}<*)Xd(P+1K<Nb>O((#F#&H&YjeH-Z6E*u001ofAAF@D{B$V%lmr~PmlyYN0(`*%iQ(}4EBsX}JQD*l-tt`5'
    'cKiWU%`1F2BmP=fRVh3gBfNbld=v#X_cP|G`1n#NJUs(*<^ZazuP8hK12f(L0;*mpyZ{4n#WLzj@BINaTnPzQR9I5~9P)!cm'
    '=E-P6#-*Q53eqKm;#L)iIEsc044l4C;nejtt|f^z4x?Svnc&HyI<)F3M(nRngP4_D=R2G0A1M-DE%LUBmX~YYDyvgKY$G^K3'
    'X<lD?DN%d>|}601PX903-f_Vk3MBeiJyxA@D#*0DS)eeq7#ODtvh={U7#yC8{XBB=%e>0V1mVef$9e_3lGKVE_OB@gIKGIk^'
    'A;1spg59KeAc*nSOGR$Tuf{ahO<JOTxc9I=_0iJ2ID0|~jMC8cr3;E(+I|Nngd0gx1Cbt?QH0R;&If+#&3f*}RRz$d<eijyo'
    'n2!8)1H7NXr1vdBc-RS)M*eLu51M=MfqOad5ynX{R-a5bke=I&oa9{ui1K<Na01wD~83T<4CpR28Q9l7DKIT?bD*YeDDg6f!'
    'E&T_(URn6~DEtSXPm1bSC_DoKGTtgHzbpR%R#sjq{GeV9)h{W0e*=La34)-iC_DxOGTsWRdJ6vm_wEEnWB_<6{R{vh_-7&gM'
    '*v!A4mo@)30c(@B^+@Xz`+9y*nIy1QczS?AOHXW05iNl1;zl$oxl0@8+?mc^8)2@;`pC_k&Ub_d|x3ypX1mUD7+H_h-$B?s3'
    '*R7bmk*`Hz&Om03p3Nd<g--`~f2OnLmGjCp=dK_4Ys*00ILi{2B!_=CREH=)d<TJpkTc0iyriD0~3{am^~KD7~7rA^cSda%#'
    'wkRpNi~XaD&>e7y-SzPb5T98J<BNP;Gx*;G_oC;b-?Ec_oX{1*Yd_wv<U|6C}%7XtF#Dy#n~yto2%?h3!3Cp`djB>i7rD*hi'
    'zN__u3d{!mA+9-YeRU)!wfF&jU+yMYM1BqvQ_O=b2{|J=@ia5sTkNnE7{35@d_*i%+eL}f^|A~o-D0~D0vCWFAzb8Fea|}-c'
    ')c}g_RVaJ_{{R2+T>m5eUok=e95_(_A_yR!C014?Jt!L}JSYSCmlyGn3Vag*!SV6=D!&`m6{RP9At5})0w|!ajiLPkHzBo$U'
    '_e6s0YG03Rq$0Od>kTw=N(m5Cp-uQ^!5TV00M(2Jp(dc7l4W={6Zl<Al0uS{HG|qCIm!5Lc)LmswF;1%#(a423J(Z9Dc$l^8'
    '=hg0Z>pvLw-LgkO%-0!v=+^sVDx4&#Wx{2f88sJ@^TKTq*ns0@VQST~#YT0P6oODE&W)1{|sYCp|%QTvZ`uY*#3JfCC7N0C)'
    '<jD*t4vS9mAAAd4Zr%v>S-N?b7l|35$R6MQiVRaLb$;vAq)KlRfmd@TXbPC!s3JSiXm0000jygx7e9|Ro9kz9$FSbU`c<>jT'
    'tBfZ@CytM(vRdw|$ycYo_jf0~60R^(njkHKB>;EWxHUZ0<sQ@Uvd;>W54!x=XD*QhzJ^(rI4g-SVC_Vsj%?|^ps;Vb^9Rsn='
    'PsKC;D7_!CUjrbn{U<yC1Tx-CtP(P7C%$>G)h4{)0sX`O>Lh=lLMp2vd|gw&k|Hg9{{e}qs;V~r7rFNh8~iE$7xLW?0|Kh6C'
    'p<j_w(fAvE5Dy7JR$)Py#NR<{y$1;001uhA1}Ng1mXq+C{VBcd<6xS<@xxk;z;s-2~2~W{|1d!;u-K$|M|as!3ht(y5|3JAr'
    'Jy5Pyr(UUDP}PCp{&)UH^$G{~xi<4GvT9{U`n(vDJPl?RO}=2A%(6Cj4LB|2ZT4KS%(4%_2NoT@_(0Jlz8^kPG<`3nKg>0eJ'
    'dSS}J^7Dm_TNUpw1eRwsN01Nr6-#SNn<eh2sN4Fdov{09R1-VMzPDLeoJI`0j|!00GE00pqkPQ{|Co>eIP9|KRtD=oFPD7+y'
    '9Gv*5muk|WC0wKBJP!B6|0zM&#fLtpI2&oONwW>HtkOYa57<?B2h{{6B{RPe~{s*}C3{L_4++1ENKLv{J|0jL{wB`>3KcAf^'
    'zCsPn4jYtID82}C?jq5?gC{*>a9;-isQ)K@M73WBH-GgjJcR>T!U`&?;w1hewB~gqS6o*S!vpFA^?yTHV{0!wOCSIM001bwU'
    'nzVS1sulE0`Xcd{(OxA$>H++D!g_f{c;5;JOBertnl1c*Zctl@#O#r0s{OezIHO^mBm#leE<L|ycc{0Dm(yO^<4qgC%hj7uj'
    'NdvuKCg@eAWdHy^FK}zW!e)ycGkzi>xB5{wI7j1W(P3tdBpPCp`g9U9nIhKtKgm;*aoGfA*hz+X$*CxT!eCfGVlex?KMQK?w'
    'g%L4*ATjV=8bcV8R){N5)#7X(ku&9p1O|0nzb1M=03v^zg2euIp({r{j{|Bsxt0cvV0ik$x`y#?YTe?@<36C(UM4HXrI>Q&<'
    'C&;R-V|3+c}2raziA--keXd!;S^B*C6UVQNbqxt*0s^TR5UqD_L4+khc;x;Y(9|R4>O00sj`zO5uPhSD3{&y$-9}c}N{2vlP'
    '9RVXFp`*V45CA9q9|VmCWI%ujD1RB1l_eqm+~~i46~ZVC0|DQ6e;+D5C;^Ruqo6B32cTjn{swa9T>+{ny$3QaJpgkpJpgijN'
    '2(}32=Vm~d;kAjC%v3-4|}vKzbJkqGv*Eh3a=<V9k^T(0bpXniX=Tq`y;-5K0g3Z1;$lLmIO{#8+`u(YD;cuDf|X2{(m+14@'
    '>;q+$a7A4ZRP8ivRa0|0&f9qz!+cEB+r`Tqyn@u-zj(V<)}<ZsiOU0si>-dMZBwDz5h@JRk&5%?hkKYyT&GW4B!wSf3X^@qY'
    '+_BfLxjzyJOGB7BPh!4!}QpEFocV;}$k001QX{sRE{{kyk$BmDja6(xb;RpQ9sevidbA^bckJsP^5yP_w27X=K(LO}|O%3>5'
    'i9RdFz1ac%icSQa|)$J#I?FiLXs{;Qx03b=W{ha~d5kwgw{PhB#{MraWTnz#U|9z?oBED1q{31Nt0ssJiZ|W!hV6W{V_Sb`f'
    'Cp=&Ti?qq3BCG2sJR1c|tjU`ItN-^ZJOBZ}1JCCtd>aJCNsDYUvu`H8;L4*Syx0y_RB_^hS~6+#<bn`G2*AVdCqF;Uya6lx7'
    'XdW)45V1OCp;qs%(M%ni>?1%D103P3ZyE!-Y32miKD##1y$nD@KAsH|04h2KL_^`!#?7>n@kxI13tcre+Wkb;!w`~UIl?D4+'
    '~!R{VM$&2o7I~;we1A0}yCxdwQz8^CLc3xjFz-{r^D|$we?HJ$<qv{A2-vfr)|q0R&34h@0ZzuP1(5N~{k94i4uhzXMCOLS6'
    'r2o&O&RQJ;MO0i&a_u_M1^XbTi1{(mYeA^e8|brY`80V2F20qN+vx+=eZl@%o^zT$|R2}{=}z8=lQUm;vxR$M&-|0ge(4kSK'
    'Xy)9fp0-$a7|0KQv3@BUy0<cN9nZLgQjLWLrL4OhdPtPa*=kWCp2cm<aCw(J~UK=PXD10LWjI_v`f~qKdW&?KjN0To%D1M1?'
    '_9Hz=SPVM?1elE{^PCR>>&?w|D!c+J{s*%54Hw)g{YMI4C#a~OC%gay48@3(KOZRmKMc(w{GTcOA0oE@Pd_MqCQKncAcHBqs'
    '|AX@$fK*f{ZuM_2A~ZuZ7BR90tS;epWP?@AoE-o307QCVjSY9@JxU8pL{b3Pp`kf996Il*aMuwC4GZfAOHXW_`Dw~yjcS_U_'
    'gKdF`R`46@~dY#!#>R`CQRn0r31NJd=O@l_d=)d^`iV_XU&ORw#Zp%fumnHF$V_T=xO@2Y>b?Ja-1yRZ$$Oox};8Bz!UjgGx'
    '$E95_h=d=7mJq9K4g1stl<2yM_R<$M7Gs;P;pjUqgoybl5hsJK3ADEvJG006D6je#iq6$6KxsILEcDm)eeDypryCwvtIw8@+'
    '2{p*S+JQxGKNs~veswaHi1akI62wqxZCqJ5sF@#>t{ro6B8$=H~H6@EEychzDlhjo9C%ha5khII2RrUKQDEu4(jgug%t|$B<'
    '1hn1(2wz_UCqH*`-a%dq001gK1y%I`5ClUbH3Fa~eHgu6)mSM$oJqVBfE@!^#^OKlCtLx1{Q*CJS63#!<+QyNfLtj29RtBA;'
    'p5`?{sG9N3=;tYdj3@^KLDy!RVTb61+VRcNq@gDuO@yZa_)TzS0Vo*6ZAHm4Iw{1%dM;Y4WAcP)io-=fr-Q5C%gd!O1uV>E%'
    'kLLJ${N^LstO+TnrNfp%4ns@JD<J0f~X7)m%XV5&!{^BYZ&th*nlme?hI#A|m|21OOtr$^5F~yg?x}hynn={x5$jzNn3jD10'
    'LY$)iS-Bckj5D0~9~Mw2M&^(Q<91<9KRiy&|AzA1b}0svZi$_xGhLqT5|S6x&ny&wR6KMg3n2muC@TvRCjVu+g#PXxs%eg;a'
    'k4jUiUD1AS!A-yVI0hn?szl-<R{3m<@A$%Yq{Dvv~3<T5#YPk67;VAtA1`lWc!+I#Z0Rsk;F8ca=`~d~>_C{h$4=11gHLdl1'
    '7giy>NdtYd{#XsDd?x`=0}uWsJs<%j{fJZ$0002{fFL2fSpuKGx%V3r19TO|#UcDwBR-!Itq=u(J|h3J)isMJd_M(v_k@aYT'
    've|q{89l0lT}qHyp{xZ_s4R5Ew?9q9d&=hUT|6>e9{3qKo9gHe0>9bb+t7dICl^NAcLHd29*{6I4O_;7hs&f0jjQUN-De`0o'
    '5%7t0;UN0S2RDTqyj218v=ht6fzn{2T#q-HDr75&rxE1hd_Zi}m#YCp=;W`PIy$b^R*;D7+d2kCQF;s$VGl)&kC2+yJU6{2c'
    ')oWZ?cNy!-_E%~@>!zW^sZ00H~W)@xJ|C;R{dx6ROE|LQ1z0CUyP4FmotJOBf)?FoBTe<(Zv0q^Ywi(C~aya55O<pz@~JOBf'
    '2<;9ZM)hK=g%FH6X_b5C$T;T!;EB<;bD7-)cg-H$KD13wi@AZayRP`vl0Rb@XL~>jeH#`6W@9jl$*C~Dix%UqPVy)^YJph9t'
    'Je~no6c?8e0|HzL;3&NW?q3=ARe&jfTZD?=DLeyQ^#cfUiz=$dB|duuY7>A)4pxmgPO>C$0w;nH0SN#9{Xe`x2XFxZ5JCv5E'
    '31hre?iqP0VjN(0=f6Zl5#0N2n@{(qg@RkD7|L}TmcXPf=Nx)4Fg{d2Y@Ji2?IllH`nUFC_F0y!XVrNswq640mPERcqo1WPS'
    't%~swX`R4POaYRjMa_0d6gP00p=Ahgw4=zp5%c$^lhgP+BU#qtz8xC%tO!T=xN~ttB-o{0AZYB`5w%4Al$+AwBB|C_g2{l3f'
    '7=fGK=n0tj-$FTN;zjeKheUf>+!q3~D#_n$&uePuNSlq3AZAxWo0e}7e0R3HEV0Mz^+1Ap;bzn8y!?*VmXMU@r;d`{I61%iG'
    'Eydk_dDLeoHN0R^mDn0;(f)N0dDLw$hVY~q*{a=G2y<l=&0S*5gK#%$AQ$Ge7006bEX+mB90uo(+gcbl^3^*2$0WpwM2N?he'
    'S5{cy{t*H>A$(UUd;tW3C_@OS{a+_M00Ti7g$SVPDExl}jS)i-_5HsmKOC1D$PNRouO~bJ1YS&$3Dy6rCw$ceUUk?aeXpx0y'
    '#53}p4u8!zbYqu00n-YTO(Dvr~oKF0NgtOD=54d1iqD55?}tRC;Sxz-dxZLRr=^B{1*foBgzP0|N0jII|R@PL;zp@`X_t<1x'
    'pbD2vz_7sNN+5#S(!y{{8_E;9N6a1OK2D!$0#7#3B7SUm+>DjUv2c0b~wf#asacRaIJm#><@r0DL(CRjdD~`~eez2C4{ADLe'
    'pu2>>lU0EjET0Q-L@`~ZB#d<C8lPY!$w0tkKARe&sh0Dk~1J^)pq6aztzBtm}~|5Ym78NCBnA%Gwu{DK0%f7A-bd=CiKl`nA'
    '|ux-b7;v`%F3IMN~SX3Ow%P;;?4y}9v0ajL8;rs_8{Xeo1$R+&&03rP&KPSEk58z${2!biR2z>(#Cw%~a4GR#wSvCIv{6HWq'
    '`~ZCk05LoO{55?A3MV}PkDUQ1Dg6sTAw6e`Tmif{0iOiHD4bytKqLfDekuhB0E2%cb?GX<Cy)QkBD`TKz5$BFEWQoP%nTzsJ'
    'OCm-VF3LoJpisDeT~9=Zv{923c!F4G=w8Ijg>VcJjX}?es5G%AOHXW)chYJ{P-gLwtRnljRxWzp77iGpZv#M0Si~^sRiOVfb'
    '{=Ko+JkmUX!n?5raBOD@hT7xJX{}RjUsJsyF~4y!rx@BuODboC7F5074M~nkrra80`Q943Z>@DT4^ruPO>0RT%)lTn=6d08('
    '5HUH@PqKieeEF_@bG3juK)@sQYwZEw#h008Nw1pum58<5yZY}?Q&#Snb$2*z>Ski<!BZ_^pZd;tIs0^*Gu5O1;P4Hp^+5!Jt'
    '{0OIGs58wa}{2Vh(5%vG8C%jz)9!wGv^}i@R0KN|mGqt@aJRk%<$6j^Sy)7p^00h48K9>Ej3Mjk)1NXkRSNb3+y!HWpu7Bz&'
    'JRkz!zJ*@?D7+s8ey$!wUjCpcJOBfA7ZZQ_=qLX+UNaFPz98tJT*Ckf@dH2bADSXd5nul5pyG|dhB=r6Y}6SC5m)|PDFtx=&'
    '?HR)ppv{DT_KnZQvy!1&5<Fz0SR$9B$*^h0+5g)2N}Ep1^|$R2}zQVDF&VaRdFPJWslq^T?4=l3qq3J0U&$@eF2UregKe!T>'
    '*`K0sEc-KqmYF-2)_@0md-B0RJhy03m$=s3^VwA%$H5iVTn35xfIj1qK}0Y$tYN+l?V!{aR8IfCB+w+pqyAd<qf3paYSlNt('
    '2bTmu88l@$ezIDA0_k|awRga}t$2MRciNwRI*1^`PLg9ugp0U<SON-8`6T?h%i0f2o00Vq8H3N3s9C%pg)FFgQ5oB;x=I0I('
    'eT@OmV0fPSnNf|;dy#azJJpc`T0TI6kaU1{-54LSP3<n|qf~u-O4L5CF8<HcvBdS7hIK~O%K%4~;L4@jDSqC@(@ZbNRB*+i|'
    'oCg9`;z=S&TmvpW0LQ%nsQdvVJSDydVB1^=-U9;03|j*4KY#KkTn7RGt!i3OCH=|3Cp-`k20-Q@RXlPa0000y{K6r<_`L)CV'
    'B3#fk5x*7aU5Ks0^61(5h8p62?|w>9Jajy+?FKNGG3DaDk4071lA^G3rQ9`eE|XyfYb<*)Ff>SK$uI(2vuAI5rNj!Tmu6D8('
    'a$sRaDag;&Dj~09*+HoNNpcd;tn^;*ymAO#(n2eGU=TTmb@&;sEylNWcNUjgT3B1OJT?K=%XN7Tf-nlD+||i3|e+0}$K3uG5'
    '_X#tsYe|6iB>uGO3Y0pjNX@FILP0Y1-HBE13l-0uO|BK-g;d|m>+-`zX^Dn9`4-eg=C5CQ|@{+0bKJpjfLc;P9&*nZ~`J-aF'
    'W0pCOd5CsBuzVDExCqDo_&-f4mfEHW_0;c)^0Dmbz0DWHoD12ZAzVDt?e*magC_DfyyaEB|8Y_RE8$a;B0hl8HC;S5he*k{h'
    'Rw93%BT4XlBLaTc)EWQ0C4B(^1tZfbJpcm@1IN4p2&&>F`Tt2m0{*s=DLw!K0A2wRU!61LoHGG_u2B(w1OIUVdjtTI^!z@aQ'
    'Je$50hBxq15lhh-2o&7Q!GCKzLgIt{Q#H`CxuTD06QTAzs7C*e+yoH&0I+-KLB;j2%iDs+xA>b0s!4?4+(q?2;w+42>_DzKi'
    'zDNp9SJLBn$%s+mz&;Y|Y*QqzzmX0zX_-%m|%9IDAP0mLwchirfSJ0f{R;02>Yi2!AO*0NYE5p8+_=lL0R!3mBP8hnxjoU6v'
    '$E4w^%Uo)g9#d<6maBw9m$VX9ZZ0hT0Ly#ZDJ0T??vJOBZhB-lDBJOEv7*PU&soB;wzB$p(XodKX+Z&L?tDG9y-s(+jTUJ+I'
    '*ya)aPR3d!=iYGn*6Cx-400ES?<ObaVs(yP703paIy#atNJOC(t0McE9s@(x#-2u8?3vt{TDtrJfz5tDFT>+8Y0sRG#odEz`'
    '0Rv6~Y_pvte~(rGqFez8vAqqpog_{X0061{1>6CC2UQ$UK>}@?Bux>#2O&HtoB@3UrF}D1A$%zzh$H+31srkPMl#!G0Q~`Rd'
    '=Xs<4V?jkeF+172Mk{UY5*vG2?G5ARlE%+JpfvL0RRmnYz-49{R13)4FTI`8w;HQ0DJ>pspcfT0jMW_0Lu_6zW@ds%AElKod'
    'IMH0|UvO0e~X>GX#(%0RjWb2z>z*ya8Pq$ejUII6MG-2cVt-03clfhkXMTD188j`~?xgFaTTuD84tg4SfZL{RJUhEh>BfGCl'
    'w>Y%4ziz_x8HegL*@H+%pf0J6QH01yR$IwJi(1`41DAr(OPBR_wTB#68Ld;<}5TLGK^NhzHHP!0n?ViEzKQC*(}BmX~1Vgp<'
    'Wd;wzw993Hk-(CSyGTZ?LabyBu24LHgd;xq_2C8i$X@CSklQNJK01uT_;%%dm&<K$bDp(?4{;B}R;>nLBNP;9@Gg2Zdzx~w|'
    'fC2&!{GMEwT>-r(yp;w1m0c?etF5&t{67I6Z7M4$eE1>$Kc)%|1N|v|AihP2e=0mc0f4INUn>7UfT;Q>JRb#qu3l82==xtMd'
    '|?CEBB1(uUVITDygvX21D!JyB7pe+S8?J`l9Vmg5?m`0BB1_%U*Bmt2_Z&g%_$5s2KBG10;)K`W;<UYQ!0uDRH_UM28|rpW+'
    '%2y+Y(&A3IJHDs&O2^mL!R7+Yp^4r9h5QF9B`Swosk{YN`!W$pmKs01UuT-YYmgyf-dB0Fgr8EjURhJ^(;foQDtxKtdp2Jpg'
    'PhJpcwRd;k~+LLmTPEd2_AE4<|a93i%0EIa@Z0yJix0kCZ<d^{j>{jOmv{H~sF00bg@ZCN)(Bz@@&AX|R|Z5uW#eFY3Jygv|'
    'PzycTy!6ybQegF;FFg-%sARfE{EIb4(egF-?AOKtZLl_Q$S=b;PJOLOJ05Kq*eg_;?P>lgLW*`Ne`v?^k9LA8QG3%fIM_d5}'
    '0q|beapI60fD;;k78yMgf(!=(n-ETa_n&+N3P20B*Bn)V4Zs_aYzCeOPzoM_G)5=9AaHE~kR(SbC_MlGDLeonzCxVXA-!J?U'
    '*8oasUZM24_E`{>c9LCB0~Ux`u-o{=lJm?yp{k2g$VssUvT2*01f~LZ~&SjN)alnt-Th&A_QJcR3ZwmzbL#P0)^Tt3abzSKm'
    'r7Qrd=}vDz7L!J_Pq#Gphgp2`GL5mLgp7Cp@78K9*c7sQM5AK(+*)R8R?k=w26q-UVGN3kjg=e_kd$KLHM7h6q{t!wgFR6s?'
    'd7kML8_A%qA3s{QrGRY{V>iE9_mDZ~(<`hS1_aVbdv0ssIay#D|dS5@^TRmK_cSO5DzHr4<D^;K6?RpQVp{>$I|jEevWe_z)'
    'Z|8Zm^{8)Vj)qWowPZGj=`iWd80aRLRtNtqnAs7V#Lq;gR1#KHD`~?^%06?D!03=1d3k5HH2Q<6@-bqyzz5##)-2p-U0Y)o4'
    '04Kcyp!^m50VBWacjpp(8wC}m!RS@SP@5M3A_`UY4gWZOg4uus0L4jPQ}xwU5ktalSCUv<T;&CT>R)wns>|>ffPx5BU1I+nf'
    '6_nl588YQ0Z?nHt$iohT@3{-{saXXEj$1!yaN~sKtCV}JOvmGKturmB*Y-xD-*-5BJsr`JcI=W#o_vKsz~xE{sQ$44d0v-0I'
    'U)KMFDU1*R&-6zmN?Co)cC;{wu^7+$$gie+Q5x1TFmo#k~=Nd;xrQ-3fpZLoF!f;tl6SA$)HJ>3d!t|5dgFVBJ$yT~o#y0|T'
    '=U)_)gNQe!843fu=MeE}FM{Rj*o2|NYfOT!r4O9XK?0ARqjF`pNerKk*d1952q1RwyuL)A48gX{zB3erG)o&i@}2?u}?Lgf%'
    '{p9NN0Dl~lofc+sU89+)QdTF*TzB3ho8UQaLdO!dKUqcmv{vrQ`xoZMmdG*bl4I#g?tpk84Jp@=9z$^j)l#ofoe+N`z1HK^;'
    '0NfWC9)M3hd;~5%00ut42Y@7ly*mLIIDk;zF~T4!zYmZk!@U6r`~lqqpcov1Q!qJw0jggyfFv!w3ndA1#v!e4YYE5$eKny3q'
    'Zt4)0w75o`~02(sQVj$Sph#=51^j~LO<31eZv?v{1SiR00u0+3zY>Kz&j6n3n$<K$#MVybywFPRpQ+6KPNm6T(N&$>kry|1p'
    '!uCQ-c^c097DSyr2WQ_g8mu6Mvh<<!KjySA1syH3ba~5Cy{dzE>tb()Z>ge31i{apDq?v|a(uiz9v@+*Mrxq+S8fgP#FlapD'
    '}oJ<q%YA^-URkS7!ZegO9k1EL{*{**Lc0Sj|{w*pnv#^T7G4b5K#7u8iCgB`s0Lm_<J5COti5QGP5|Nqq&!x<8UhY@`MRVO?'
    'j1XiWT5U>ALC;asVcdbqV|Nm83DEuD*4FL-Y7y*DH1(svV04S{XHv9nu+A2*EpsN2UJzw_?7bgG!5CValg%AV)7y`cc2};33'
    '0LJ2fp3MtuA-I+VeO(o*;so=2MG?ZG0DoK|5CcJFB|rfFDK^d(K)EISV|@jc0RW;Z`~@L>;7}34necrnj$JGLT*U$ZaY-T?z'
    '&@QPbqv#7EuJrqdnf({(EQv9T>%MwGqPR*%W9kfA-y4hoCV!CLJk9v)cgy41^qXTy#WOw{AVLQC=(<-$;}zY8o)6b3J63wAv'
    '8q+|5Y7T+y&hakX#J`@O1z4{SR1Q1Ee+m-#uSf6%PZG@TVw!0$^VQv^B}y33?1q0de9`pZp<R4d5z21PKjQDLh93007rF5CK'
    '6#dlLfPRD3GD00h8eRez1*C!Qw|luWi7z(E1x6Y!MX3-z88fW#VtKuvR<5e<DEJShAI1`RmI0+306_dk4P34pJ)*8d#&|Cg;'
    'm0DJ)g3Hn~wRVlnIU0Z@(8BijA<w#my30+lR9RQFtD7^(7eF1P@BhsXuIb0!qBfot$(HucUB`SRb4FLcT3?mDF@kf97KZHR5'
    '0QA<>^j`-cHu)RCM12W0eLu9_2mPEGy>X4)L0$#WBq%)qiTyo|y&Z`jflE-m34whRk|@0ZTp7R*oiR*Z1(yxy!zz6RU|n-@A'
    'w9x`+$X&$0G$g>y$6AOQGP3tl$<FMfUyLBqV)g<08f1l)eILA01X22o2{S$eCq@%>RR16#*m#!OuiHHRookV2frK8m?Yc*T_'
    'wW&XPlQn0RC&d_Y}h>apDx68<4#R2^s-ME?fZ`!78c&Bo<shofQkc4Ui%JGn(Xl3%xN|Dm@1E3}YvK>GWLx0TmY&9x8kQ5`z'
    '$N;+32Y-8n6N7j9fVop05BZvdQ4eMMJXOML@!DZB;!HPO5S2Z<cU5)e**_P<44V_FTL)Lh#F{=YWS0U~`O6%9*#D!c$)4TF3'
    'eF8v8MC_N7t4+8>_P+Spy8+}!OFVF8zA@xbkeFIkvlU*|+Nqqp_C0JZBy*YFJM}V9SeFtB>M<;v-UI8U>+zs6~HhmFveF1B{'
    'fdc<H|1)iTm%RalTt5NQ-yj7W0!;ve1SBCnFV7<UiyeSaUn78$_I(F?ok!d%JQV@`!NG$N1%h%lFZ@4!F;@zId~sYIDSQMW|'
    '1eLY`CLz&A)Zgk>wO>2T>*bwAN*Z>VO_D9DtrN6v2aygU8LO^{d_H4p(^|X0{<NUqxIYid@B(^av8!;9044Hd{$E!c|czSd6'
    '8F%m6&`-0b%K7<tlvO0Syf$l`1~~R#?Co1OPKxYd0!A0Ne~$Dm(@g!1yRU00YaDbD@DjDtrI|C^$ZqDm(=N)ZCnyDtrI|;PB'
    'AcDtre4u<&qjDt`cQa9|h$Kpg|cAc4WdV<<cT0s#O6fqf7Hz*PeY5n#ZBfhm3401yKKoxWTFUHg|P{MnuRS1A1e0-T8`J>da'
    'd11P+J1-ti#LBYYmzz_z3#DOV%6aff;01YcV7Xc+FCMGKW1C}-@JOF$H0e}F!)DQ$i#c)tiEB^pBHI*tn051Fl0buZum@0f0'
    '0RjN<SSmaK5&fJ(5Cg-SLSjNGJp}+OeFVKB{oDmW04o0g!@zhKz$6pG;FT2+1VKX}M8Ye67{J0RJOnO$1YR8vB`Q1w0W~KE3'
    '@iUB2=-PjJsb@xz5ojg0B|b506;)|C%pe%1rP=|Vqz<Q3kie5D*ph$fC($SD*+7+2L~+v1S}RRy#Q7LfLQ*`_~u?871bC815'
    '5}v6)S!RoR}+p1}Fu%SSvpfU_e3`1p+ODLMpxj2mlZPz>E?=0|8W4baX4f0s+H=EB^;#eN`+y0AeYB2Z0!Y5CQ;6eglb#Dm)'
    'Bd9iX_^Ej=61C_DfH!7##Naw<Iz5H5WVPzVDly#YWD=fguRehC9YEItoF!xsSMB0R+ry(OI}d;kJNNw6Y<DtrV20GvE71uVV'
    '=HWw;91OYcTJUl9V1p!=~96T$310dL3DtrI|+}P0YDt!Pj1cWO63J3~k!ow^500Jz(1dx!QD?bicSlBE74FQ61EBzo?2}k28'
    'd;l4g5GuSBT_>0<JON!5Sbf<aNZNcsT9Z}A6~LC<-79<%0RSMJmMZ)KG5iTDd=4)D2@MGVY%Bi=z=;hjya+3N5Pf3~EBp-s3'
    'jjErDt`qWn9wQw2wfjgE4>H^SwmteJkA0DxjlcrEPVmr5Cj5k*zhX+5+X({!@(-N0RadIFEuOwFF<@;Ed2)CDn0=KPyxt7Dg'
    '6Kl4%34|DtrI|;PBhkE58o#uplZw0m5K#Dt`eG34$m*1D-2TUm-lc19&1o@-sgYLb6+H3>zR{JU|fufC8DE$(I}=Jt74Wfb;'
    '>X;{1;iz*lrB0o7O4Ne}}<(gF=A{Tp~)#WV@i94Y?y0Ng+TDm?cp{2v6l_rfqjLqjKi9#Oq~#VEcMy7vTp0T?(qDk}T{0odH'
    'u)(`{%*>EVm2)ci{!^w#$JOBa!Vsdg?DnI%q0m3Kz1qC<vK?s0=iHRya0V@3%$`L!Z_V#usd=~|VK|%=s-~IF|yZ|cv9|HF7'
    '0RX5e{XcnJPXWTg!O1Fo0wFj+D}4JRygw?v10(?eCMkaa5GE!l{2vkey8x6x04n?iSRW_;AC9Cf{RF&Rs{xoWG9oCv7z02E9'
    '2^vuD*ORmw^%7Z02o3-D7_!LUBO~0eHeMX|0(?ffqnlaB>&s-9}FRUD<S<yR-FO(3XF(q5CuS8Fun#r7+KAMC_erHIb9=xDt'
    'sF%d;}6hUnCUNC%hkADFO&^fC3FFya`!14=Vl#CnqTWAGPj&qg+%gya+4&A74>IVrwfr2r0cwxDPuh1_mhoAGcil0X7yF77z'
    'u3{#;xteg#z(DE$Jtot2y`{sowrDEt+jF;FNx1_8SFfG8?`0=ZlzDm(_<9VfjNLR@nZ!Nzndd;kFf4YgG&Jp)`Rd?$SkVk`a'
    'wfgmdU9~6M@C_DfnK4llz5CH%K1-$o0Vo>t)sVe^yP}tln`~v}SU~qCOzXxK&;U~NRUnK}~@GJZY0sx=@;BqNH00@GB5CK36'
    '5&&cYogF`)D}4`O3@<7?EGqmCd<h|S(pM_K06aWC5CX$2gh>=Y04n_ks6==w`~U&)@cPv@{t9{b1w_Ftd=D#rEONzMB|rc+y'
    '$8FV9jI6;e+xoDY7hi~)ByqmE!8T&0GC`)D!mf`3cm?85CZ@e0aaF9ST=kSz8k()D!&AfkeVyJH7q_5Kp-qU5Cec9f&!vrD*'
    'XWpDLu2gEqoB3cPA$&{Q<XLZ=9Sc{1Sc>P*5oSGQ3=C0b=6gsVuz(SRs8Q$DRRAoD={VD!u_N0w}yJe<eUbVkx}>gnfy@HoX'
    '=&e_>qQ+$wwkT?ud~egJ?d3==B;0{{>zy$Odcd=mt^_eql=sHi8t8TR&Hp<Gx{D!c*#0t+S8D*gjkSQ-OWbRs$utdJo*@d2u'
    '<S5qQCK-dBt69D@mJwQ<yY(k$&krM%+#Sj94{PkZqjR~zMJbeW+-oZEz0E&MQ1H*qj7MBnLfOi6bAdmpSD|`T0Cn-DtA$~bS'
    'LMJ=`5<?*U%WD?^xdbxiKo|le0Vh6JNt0jSmY3BK1Aur~aVPx%b6f!d35^ByD!m+7DZV~3<^>o+0o1K1JOBg1FoTGS{VIF{0'
    'SOHW{VG2QC#R<;zX3De0bV&?S1P;!SV=3q0bR>qD1HC}F<DQ2Dt-V74JiHxG~N$44*<#+!8bEs2_`2sD7*m?LwqDSm=^$=T@'
    '@$-MCgAiJONxEC%gfFHR5V}7l9je5dvWX11S6!5(CE;*H<Tf1~XkN@C2PGJp|qpfW9k#1Hu9UCwu^09|Ac6s1Efgz6F68UH|'
    'nGfPxu=rXL7{e*aWfA$_Kw5`tofax8od1$6EMAz%Qg@F{!&0tmv$U|uME0esacegt&pEPMoi9p(oOCq1WgTu}iH0*HDlKL8I'
    '64JmvFUpF_G*C~Dh5L^NDYAJmL2wm%YD!u@N0VsX}vE?DZE`Z>ADt!P43>O!Izp~wa|2CH@d;nOdDE$ZSe6J`y2XhQF0uVF+'
    'qS`9F2U)@1D*OOh|6VHm3tX=&eG9@2b0_=(1oPFyAOQdf7s6`-IV1f)Rw_IM0a>F0ttvkNLSS+%egOg_D18U!4|juriYR;sT'
    'm@PG?G=Fo;}O7W0swS&R`)8u0s{dFC;b3$5knEw)YdEf2oZp3D}D<JjVSyCe*surR42Xw^5tJK0tuxmy$5{_YkIy9fBbw80h'
    'N^%pDO<VU}9h^d<X#rC6!ewJOBaQ0062gKLa;5HYhv@Uk4nR*eAReUIhqH2?VPu{{r9G*eiSnTx}^n1A|E_d=I>bDE$cX5de'
    '$<7m(0eDt`dbU|=e|3IPaUfTJsa23>OUC_D^a1=k=bJ_2*@Uv-e2*D5>+0T&1W>K*`3d`%fW4OJe1P<#hjPgN?t09+}31GHY'
    '#mz)d}EdB{lUMhSLT~BW+J_~~ZEdLGl%77<61GMg(|1ACuCnqPq0CClw|JEwJ09_4QE4&Fnr2H9t0}=goRtz&40FeUB5B|%W'
    'EPgXG<_y09P#}QoD*OlmKwv^^EItp3r7OM`JRB=O2b|!*Cp-`ZbMAr=aG-+eDgOfyKu9P&0bYdwf(+j$JOc%__CXNc@bX?Ne'
    'FX3+eF$`(Q-bR%J__F;EPM$8VDQ*iDm*a>aA0bB{~U6HCTJoje7ONrTU%QoQ2d_+jeuf624n*hfz*`@(**w<0?-L}n-hS30b'
    'l;8r4mE(0A-sS0Ne>*|E~f##{Zw@+Xw($1p)|l>wqZz1HoJY0aaJOqJIHEZJQf`+|?m`_MQW6og07|3Dx_mp#L1uFqXFc<a_'
    '}E@2e^nUjrZjwwwbZJ@bfP0e}g%TnAhM0ayEif+suyUj?=Ls(%e20d8Coe-o~%Dt-fPt-KQfy{d|;o(V0PTmc0@5Le&6062|'
    'OElC0!03!i<s;UAiJpfk`fCGL90d0H<83TLO;GkRq0R)Y;ou2_8KY|3O0yqM|0d}7a2y46m5Pt<oZJnF}0sXovs{9Fk9oGp5'
    'id_Ssd>32`0SJHppq~XmWSyP?*MFTOu$&uT1%CRVo)17|ycYp~|0)0~Jpug;6B0lj0{=fG31EF6_X#_wCcZte<r=}nH79)vv'
    'RrKlgXn5nRpNjCx6kww0Dl4dt1SzjAugGn4fP?s_?#tN8=nimf&iTZZl41P^;f(hUMDAko;|9dy#f22FI_VT8G?fdu?%aSH@'
    'yr`2#Rsy&CmSGkNk#mEc{=5!+fWF7XiO7l?i+a0oK1Ni<~LE9|8zfSmFXH`~v|9S5?1#Cop_1o+<yTy-Os#1p!}Gui%^&-$8'
    '%>sGb!Gt-S^PA^iWH1!TVkTUD<sJ_Yyxof{ww7ri0h-U~o%oFM@S-c_sIA-xHI6F>mH2SI&B|GZ5Bh^?O_d;tgbzpAMJI1^9'
    '`zu#3}z$+^M0p3-vD*ORm8>%Zj0$mHBDm(z(Wt>-h1p&2H>MJVz00Dnh`XF2{0f3eMpTA}0E2=7g2etqDTr&Xx0BEef8CUh)'
    '87000<=@^rZTp=AT`D~S5S$xcA;5(G3+3&cS)3t$9eV$q0U6+gzc2Owf-3v~5x^>(Tl^<p3%UyYX`el{3#hz1y%DzzZ=XMat'
    'e>3&UJPFas5r*SKlYLao)O>rd@Fr_o!t$(Tq6MxFb=le33|LS+#3N1!BzgAjRAGNH{IMdoClsmDuCQupH1~u|DG8LY`+=z`='
    'XvF0BrmlE4&6=8@@{cb^b@9D*QdZSFfo2ReyQ=_pT>A2Y&&#fBF(bl>aB>TpL{hR$P7E7d+foD?JN;4Oa*%{|jqXz9GLhz^c'
    '^%dY^Nz3kneeR;^$RZCr6&0RjGi0G0e9d<_Au|Na0eJOq6g2r9e@U3sD^JOEuCApB!}8PyG&F8p&60W4SycPqRTU4tUNNtyi'
    'L2P##nUIQTm-&OCZjU;~}|45S?fiM*i1Hh~S4T8vOTn7UPsK5?5MH51q)zx1aP<Ovv!(0gg_~3|^ycxYA>HW!NCw&m2{3~A*'
    '05|`<vwS(eG4Hr3J_ZO`yo<aETm=Dr|Gt9!0iV}Z|Dq}W4FH$iG2VFq-Yh%-Tm>tB5eRjBX&S;bYzm#r_1-TCti5OLT_YS^0'
    '|7teCJB8@^9+9mU>vFuFu?*0*q;AdRv37I4<dcl8yFSA8UQXm*8@Gh0Kgy}e%Js2Alp0u1XbGtU^ZYIen+B}L{tVG15g0(l;'
    '6QH54Tre{hxDM|0I0@Tp7IJ1I7TTP5b`7gClATlOQlW0ug~n0DKV@fGG|C92W2bd70#ZC;$LI|NYgRUja!60Kr`nU|9pk1pz'
    '$`Bl9DED=TXZBOsDI1}{Af*gbpzAU}KpKK%{YEWHL|eFuTuH6Rmx4g(+#y#w1I4Lkup{s92kAU=H%z#tBM0w5j!3<&`JF;IR'
    'nI7lZw06`3AAOn32U_89+AOSoUAT2!*KqGwjeSsyP89)Lc-Gc?3l>-If0XLWYe1QQMS6}s<=LORGCxTG`0C;!<1geje2@(L<'
    'e3b!@V_H=){0Jbhd>1T#1F&t|5CGGF1rSMqN4>c~{<$~-oRfV4RGfz(O*{!02f#ouyc8e+01tc%5CF=983tejAOHXW{d^E00'
    '00000002yJOCg700000008DZ03ZMWX*>W0>}T4|4^oJYAOINr1O=}hUnI)6sq-KJ82khUffzwFf^}BaAOINr1O)=_`V#C(cZ'
    '47S82khU`=GXk2fX_qAOINu1ZBfHAOHXWuRJIq000000002yJOChvJOB{@00'
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def embedded_stream():
    payload = base64.b85decode("".join(V90_COMPRESSED_BASE85).encode("ascii"))
    if len(payload) != CHUNK_SIZE or sha256(payload) != V90_CHUNK_SHA256:
        raise ValueError("embedded v90 artwork checksum mismatch")
    return payload


def find_package(game_dir, explicit=None):
    if explicit is not None:
        path = Path(explicit).expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"client package not found: {path}")
        return path
    cooked = Path(game_dir).expanduser() / "CookedPC"
    if not cooked.is_dir():
        raise FileNotFoundError(f"CookedPC missing beneath {game_dir}")
    found = list(cooked.rglob("HUD_Map_Maya_3.upk"))
    if len(found) != 1:
        raise ValueError(f"expected 1 HUD_Map_Maya_3.upk, found {len(found)}; use --package")
    return found[0]


def validate_headers(data):
    if len(data) != PACKAGE_SIZE:
        raise ValueError("package file size does not match the verified NZQQ build")
    if struct.unpack_from("<4I", data, BULK_HEADER_OFFSET) != BULK_HEADER_VALUES:
        raise ValueError("LoadingWord LZO bulk-header signature differs")
    if struct.unpack_from("<2I", data, BULK_HEADER_OFFSET + 16) != BLOCK_VALUES:
        raise ValueError("LoadingWord LZO block-directory signature differs")


def get_pre_v90_state(data):
    validate_headers(data)
    fullhash, chunkhash = sha256(data), sha256(data[CHUNK_OFFSET:CHUNK_OFFSET + CHUNK_SIZE])
    if fullhash == ORIGINAL_SHA256:
        if chunkhash != ORIGINAL_CHUNK_SHA256:
            raise ValueError("original full hash and chunk hash inconsistent")
        exp = data[EXPORT_START:EXPORT_START + EXPORT_SIZE]
        if sha256(exp) != ORIGINAL_EXPORT_SHA256:
            raise ValueError("original LoadingWord export does not match audited source")
        return "original"
    if fullhash == V89_SHA256:
        if chunkhash != V89_CHUNK_SHA256:
            raise ValueError("v89 full hash and chunk hash inconsistent")
        return "v89-installed"
    raise ValueError("unknown game package: expected original or v89-installed exact SHA-256")


def replace_target(data, payload):
    validate_headers(data)
    if len(payload) != CHUNK_SIZE:
        raise ValueError("replacement LZO stream size mismatch")
    replaced = data[:CHUNK_OFFSET] + payload + data[CHUNK_OFFSET + CHUNK_SIZE:]
    assert len(replaced) == len(data)
    assert replaced[:CHUNK_OFFSET] == data[:CHUNK_OFFSET]
    assert replaced[CHUNK_OFFSET + CHUNK_SIZE:] == data[CHUNK_OFFSET + CHUNK_SIZE:]
    return replaced


def atomic_write(path, content):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", prefix=".nzqq-v90-",
                                         suffix=".tmp", dir=path.parent, delete=False) as output:
            temp = Path(output.name)
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        if sha256(temp.read_bytes()) != sha256(content):
            raise IOError("written temp file checksum does not match expected bytes")
        os.replace(temp, path)
        temp = None
    finally:
        if temp is not None and temp.exists():
            temp.unlink()


def save_new_backup(path, content):
    # Never overwrite an existing backup. If another process raced, refuse to patch.
    with path.open("xb") as output:
        output.write(content)
        output.flush()
        os.fsync(output.fileno())
    if sha256(path.read_bytes()) != sha256(content):
        raise IOError("backup checksum mismatch; game package was NOT modified")


def run(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-dir", default=r"D:\WeGame\逆战(30)\TGame")
    parser.add_argument("--package", help="exact HUD_Map_Maya_3.upk path, overrides --game-dir")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--apply", action="store_true")
    actions.add_argument("--restore", action="store_true", help="restore v89 or original state from pre-v90 backup")
    args = parser.parse_args(argv)
    package = find_package(args.game_dir, args.package)
    backup = package.with_name(package.name + V90_BACKUP_SUFFIX)
    data = package.read_bytes()
    payload = embedded_stream()
    print("PACKAGE", package)
    print("CURRENT SHA-256", sha256(data))
    print("TEXTURE: ALTAR uppercase; 512x128 DXT5 / LZO")
    print("PATCH BYTES", CHUNK_OFFSET, CHUNK_SIZE)
    if backup.exists():
        prior = backup.read_bytes()
        prior_state = get_pre_v90_state(prior)
        expected_current = replace_target(prior, payload)
        v90_installed = sha256(data) == sha256(expected_current)
    else:
        prior = prior_state = expected_current = None
        v90_installed = False
    if args.restore:
        if prior is None:
            raise ValueError("pre-v90 backup not found; refusing to restore")
        if sha256(data) == sha256(prior):
            print("ALREADY RESTORED:", prior_state)
            return 0
        if not v90_installed:
            raise ValueError("current game file differs from installed v90; refusing to restore")
        atomic_write(package, prior)
        if sha256(package.read_bytes()) != sha256(prior):
            raise IOError("readback failed after restore")
        print("RESTORED", prior_state, "from", backup)
        print("Original v89 backup, if present, was preserved")
        return 0
    if v90_installed:
        print("V90 ALREADY INSTALLED: approved ALTAR artwork is present")
        return 0
    current_state = get_pre_v90_state(data)
    if prior is not None and sha256(data) != sha256(prior):
        raise ValueError("pre-v90 backup is for a different game state; refusing to overwrite")
    output = replace_target(data, payload)
    print("INPUT STATE:", current_state)
    print("EXPECTED NEW SHA-256", sha256(output))
    if not args.apply:
        print("DRY RUN OK. Use --apply to install approved v90 artwork.")
        return 0
    if prior is None:
        save_new_backup(backup, data)
        if sha256(backup.read_bytes()) != sha256(data):
            raise IOError("backup verification failed before modifying game")
    atomic_write(package, output)
    if sha256(package.read_bytes()) != sha256(output):
        raise IOError("post-patch readback mismatch; use --restore")
    print("V90 INSTALLED: approved ALTAR artwork, replacing", current_state)
    print("BACKUP", backup)
    print("To restore previous state: use --restore")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(run())
    except (OSError, ValueError, AssertionError) as exc:
        print("V90 ERROR:", exc, file=sys.stderr)
        raise SystemExit(2)

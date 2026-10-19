#!/usr/bin/env python3
"""NZQQ v89 Altar English loading-screen replacement.

Local client only. Replaces EXACTLY 16,713 compressed texture bytes, with
source-file and original-export SHA-256 verification, leaving UE3 package
headers, size, export table, export offsets, and other textures untouched.

No third-party Python packages or executable dependencies are required.
Uses the matching 512x128 BC3/DXT5 + LZO-1X replacement prepared and decoded
against the player's v88 LoadingWord_Maya_3 export. Does not modify anything
unless --apply is specified. --restore uses a separate original backup.

Supported input is ONLY HUD_Map_Maya_3.upk with the SHA-256 verified by v88.
Future client versions or changed assets must be re-audited, not force-patched.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile

ORIGINAL_FILE_SHA256 = "bc2b9f92e50296a1d7c5fe1aec2046019c8bb1f445a238b0847c5a630063c90e"
ORIGINAL_FILE_SIZE = 511133
ORIGINAL_EXPORT_SHA256 = "6cdb2bbf1b2db7f3a5d4da1ee7c3fa743e8406966cdc718ebbcbba018f9fcacc"
ORIGINAL_CHUNK_SHA256 = "e6df237cf694da7e46a4c5b3678a24e02236e4efbd61d2145929c4a2a352cbb0"
NEW_CHUNK_SHA256 = "184db7d2e88697288c9a6663c162d77ed7abd4495cadc4da3b0d00c3d6bbc9e8"
EXPORT_START = 457913
EXPORT_SIZE = 17251
CHUNK_REL = 0x1FE
CHUNK_SIZE = 16713
CHUNK_START = EXPORT_START + CHUNK_REL
BULK_HEADER = EXPORT_START + 0x1E6
ORIGINAL_BULK_VALUES = (0x9E2A83C1, 131072, 16713, 65536)
ORIGINAL_BLOCK_VALUES = (16713, 65536)
BACKUP_SUFFIX = ".v89-original"

# Source-only, compressed BC3 replacement payload (no original package bytes).
NEW_STREAM_BASE85 = (
    "8UO$-(P1snApj=;00T7xhcwtZC_DfIRv0?1(lRJK00Zz+RHHU4C_DfIq19=sR#+%J00T-"
    "HnRBekC_DfI5)`n4=hP@X00X8Ix~?jVC_DfIssfO<yJ09i00T1`kMmmBC_DfIh=^{ANe3uA00Ryikpw8sC_DfIw&04&rno3P00Sw"
    "IRmCDSC_DfI8#f!43JNLw00M=yY}C#uJOBd#r`pO8swg-"
    "B0|tO?V8@v#JOBgqyw#l45hy$W16rv~i04QsJOBeE03{>lnkYN~0}I`m+n{VIJOBdY#L{SnC_DfIm54-"
    "?5O^p&00K_Bf>W|7yZ{3t5{uy^H7Gm)0|RO^K&1{SJOBelJVRDd!zere15F7}K+A9_JOBezp_Qhrr6@cA14CIVwcr9MJOBe3EXJu"
    "oaw&WT0%}e1$OtGr00Z-"
    "i8IB~vC_DfHp0~z`(<%G_0%FQ_O0p?D2Lpu{O5#9qC_DfIY7@>};!G$!00I;vY!J#RyaWTpQU_bADkwYv15_Q6t0EgHJOBf%0TYD"
    "4+9*5#1FO?QR@R6pJOBgT0xxoc(I`9s1Eo<KQ2@p$JOBeN2g99#0Vq5G113U{wcL&<JOBeRx?~=z87Mpe0`_8Q3YjT91Or0=Y_+1"
    "XDf|Hf>$M?Ci7EUD0R}o+4JrHy0&-"
    "ZERt+h92?G!a(Ho13Df|lovSox+Df|ipY*uNsMHnbN00NF!$ef}n{s3uA4o7LvC_DfIgJ=d>Y04=)0s$5w;OZ&74FX9#VV%b*d<X"
    "+x8BmQ-"
    "lPEj@1B~HRs!LTUJOBdF%#f88Df|Kh1UN~G5ltz42myz2EH)|p4g-)F*<e=EDZBy!w`rw0DSQP3rcf`jNiQfo00TfXdt_3#DLe-P"
    "jR_(#*(tmY0t~c`f!Ha$4*?fW4H_xD00U0B2n=JbC_DfIa9vbkRTe4y00KkQ)+(|nH~<1nW5?@2DZCN`SzTju*|sTs3IPhnZG<U2"
    "3<H$ok+2MeDZCN^7{i+kDLfDY2D`3^WGTD_1CR?6+{i2_JOBf&Xj5dddMG>q17qcxP9S0_JOcvUCCS(XC_DfHjhwB_L@B%p0;mII"
    "D`Y9W6#|O1B$4MSya@seSTLfdDSQC~p2KF2Nn<EH00ZmP1S7q~DSQP2Jk2&cv?;s^0T8>jSSfr616AgDN@%qyJOu$75Jg8RybJ=A"
    "lT?#kDf|Hg6v%}PRlzB|1p=|sg{uZByb}RBNx)Poyb1#ar#3*QS}8mL0Ye8SF)2I(1DFb{PAq9D{0RccC_^QwC_exZk~RpODLe@R"
    "N@uUoMk%}j11@6|^%9^cJOBf8Xl<s6MJPM~0@^eaGHEHi5Ce>0ZU7=iC_DfIqoFpjW05F400If@u~z9RJO=_$z_d-"
    "$DSQe7^5T&w8Y#R812Qx%NsUS=JOu$ZyN*LCd<p|~2oaM5CMY}r18%HBTp}|lJOBcs<7yLyDSZtK0}~D7x+%N@0l6uh2PwP&0v0J"
    "6iRdZ(8UrPyRjG;$C_DfIW@t%s8D=Sb0Rq!4fhX1|JOBdfq^@i#DLf1V4i$wIJzy!k69Pswt+FvFJOBc<0R#vlDf}4%oKUwUrYU?"
    "311dr*izRs|JOBgW8m4tsfharx1L?v53KkG4d>8@?(nQ=sDf|QimXWqJNhy2^0;FznJ6kEdAp%OW0@0KxJOBb7u_=sgCwv(N0RTy"
    "oBuSD0EIt5&Bq{s_0+OsnKu0Nj3<2EKG{h-<1p?(%%bhhReFg%&2`7CH41WQ?-3cf37JdPCD`EivRR93K0c{N@Jpc`V0ksc}-"
    "T_ntoe2Ud{09T!U@L<u7brXc0>OqxawsW02?8cVMsZUq{2v1fuq@n211UTf0aQX&Gby|o1Bo~|X;I55d>{cbVO*styaxi-NCcg;D"
    "SRCRAdP_xG^8jz00T>nl4}c7C_DfHnve}yz$yFy0%{q_aK$P74FhCKq!A;>C_DfHHrF~H4JtSg0XU2qx+y#h1EC$esA@YYyc7ahN"
    "W@ANC_DfHC=Ej)$tiph0#yYhb89Jl5dwB8#4w;KybA(kLb@W-DLf(r<T`sU1|uo_5dpDC(BLV22?7bgH6$@9d>R6o!C>iBDf|-"
    "y_Ohn*kWnZ+00UeA%^oGiDZD5F+HQj#DSRFSTh=r+xd|vd00KdpqA?LEd=mpo7RH-XXDR#u0R&Az3Mu>w0^tmY0qiM!BLcFbCUv<"
    "fyb=N=<yce3DSQnB(1J8xNmeL400Ju$4_zE7{0ah+YH)1oDLf$p0o8O!S}A`MQ8+OS?<qV60s)`~v&|_y0s@IOGnUXPd<X-"
    "DZKQw~P$)bA0v!@nwHYb=9Rk1@23|KQyaoa*JyDgXDLfGa9t*fOFmoyV9|B~@>}X3VJO%;nZE_bWyb%J{R3HUgDLf$qq(?4=s5mL"
    "S3jxC^2w^Gw4g$%xlHHIgd?y12QUFZkPANPJ0l8@694R~&0%7BoML{Wi5&~L9E;P$2JPrcNlq7NODLe-"
    "P9zbcr7Abrx19n2YmKzT#yaEA4iALcmybc2OGP0PIDf}b@8BL8996Bj{8UZMp9E~YFECRJ{a{?nNd?ErUJ8MwpDf|KgbIDHOswsR"
    "90#0WelhP?X9Rg^gXhS(Eybc2Fyg5x=Df}Y>GH5tz5h;8L1Fc$bgw3WXJOBbAy9DK0DZB>)L99ZVOeuU10--T2>zpb4B?3`t2Br)"
    "t{1F1C3j{J&DLfql6%}+1Hz_<L0<f7Ol^`j+3Ik*bQzc5(Df}w|=~fopDSRIS)EpX`7%6-"
    "k11`g=i=2`vd<Fs*p^janDZCB=SRezMDf|xup$)^KTR|zj90H>;6I665JR<^uf$^{?C_DfHk%}oG?I}DA0(Jo}wN@#70t2R*tYtP"
    "5DLfSd=&(@|cPKmn0f2|WS}C{{0|22?hYDsXyaEEK!$eY3Df}4&%+Qq)wrwap00Qx{1>k5YJOcyqz(y8oA}Kro0;HB(C^sp*5dw{"
    "&u*WGWJSYKzn)B8vd;<bhNha`IDLgL%8&kWPw<&xJ0&&7HYnUl~5duY{5{*<TydVO~R>ZSlDf|Wk3fyj-Whs0t0<*w~fJZ4jDFO>"
    "@4~xhtybJ<ez|i%EDLgy^TS$ZSFe$t_1ArkVDp_bKJOBdbwonVKDSRmdmcnrWhN3Ba7y=iEvYB)(d><!$0w!Dm00Z2)c@qE#AOQd"
    "WKaWEMN%GqzIRQaLLI4R>sjCA&0!d>3WDU`Q5C8~OU4H-"
    "(07>E}bAl;+5(0DqOTyqOd=LU53MXlxC%g(=1p=IyiIo(*_Xrgg`wB^(|9Kk&$pr8TRn=8B_##R2|7{5XodH)0{r4nZ0VE5&0bKt"
    "B{|-;`Cv4pT{|y7Yd>05#f+wLEKoC_`S5z~8A-"
    "CHnJp~Va0k$taA+0z(Ap*<NqJm8+d@%x6xpnpEDLfhj29iOwQWGhBIRV*j1{5iLD*~g7+R7X$d^iGgNs4J&DZE1hLNIQQ9VxyZQx"
    "^@VswsRH0)q;mi~}hEAOp3CScO|zDf|ZlU6vY#fGPYB0vr+J6eTJA3<A^Cjg&4aJQ4vbmn<VGycPloj2iWpDLe@RM(e0v7%99I15"
    "nIroxKGpJOBfNz_1{cYA8Ga0s{?)<+3S17YQSG1%E9mygCBI)Pi7-"
    "Df}e?ReMNADLpdXNd#yqJSqZY3bu?gDLe!MjjXhDOeuUY0;V(7ipnW`1_GjJFia6Cd>aFp0@qtab}9TN0WC>06DfQm12RDx?!wF|"
    "I6DI1t~IcAC_DfI?T{E5lw>J95CPFTB&sPq6ath&5(6SBya5975+qUGDSQV4(PVaDrzt!y1Hl4i^OBY+d<FtX(@qMrC_DfHBP*In"
    ")+xL>0tGN<b2BNtH39`J)1oCQ{1XF(MOp+pgDE@&0j*dG#3?)n0uBPSq^T*qA_AV&)S{&+`~(66Atf0nDLfbhhB~D7lDR279|37B"
    "q$Mf*90IUdS|ODwyd(mf?b?);Df~48O14#?8Yw&@0vN2OVQ4A58v??Z2&C;P{5=ArCtHo1DZB~;L(|o?5T__S00U(LMx+vqDLfzn"
    "s2ZzWDLhgGAw{uE+0ZCF00LgZOg2#|`~U--M>BCvR4Kd!0bGg&Rw=v}0?w9co;fM}M*>YbhBg~1d>R6AL)fWgDf~?W)@qSVXDNIe"
    "0-"
    "hmCBf%;B4gvtmDavLk{2&63wv^ryDf|`!b)=FFNh!Ps1KMP|wHufzyafS4n;VNMydwfJj3yB*Df}P;!vfUPyeWJm0&${Yj3p`jEd"
    "m)rk(Ep-yZ{0kJBAszDSjfcEmV6cJO}~~MsY?;DSRpdwz5KqBq_Wn0#YhCqTDGw3jz}(#UVQ>{5S$|<uMVnDf}b@UeON8Fcc~LJp"
    "mF%V$3Og5CR>j$|6H4JOKkiu$i+W3n_dO0f&%@Br1GL0Ry$P7AZU>0<DO~f~P6`5dx+cLX;CJe=%sxl?<yXd>sO7iL!=gDLfGZ1I"
    "ejVg(<u@0Sh^ei7LHEOAd$A;3<3+0vm0)n`kL~2m%7;AO&eDyb1yemzf+KDf~zRv%_(<X(_x80xIGNkhm#)1_Es&u$?q1JPHDn!n"
    "uZvDSRLTvIsyhNGW_o0<3D2v$H8Y9RkVh4XZRM{9ghfMQj*JDf~DB(^wgXZ7F;U0x={8GAt>4Ujkw1ku6dwJRkxz1&ooiCw)y0U-"
    "6{Lm)!9PRTaPq$(_5ucNZW;o(q8hzySYrVL1Q-003F<eE$Li0{^A{Bd#iX_gw+%3;+iE0#3ptasnplMC1WiT~~CS=S(VmKmt@Ym-"
    "Hehd?N)C0C|yAiI=>64HW<Y2UY(IF%SzekZ?I)3pF*h3<GCnfDjLS4NoaG|Np!O0a@?Y-"
    "T)*31poj2QUVBo00^4*)V;uJYHG;>c!DQN0HGiZ2n<9-"
    "WMmrv$(^{lmlpsC0FJi$3n70YfB6D@6Cr;gCHEsCJs~YAJs}MtJt1uj1D^x`Re%7tBRnAiBw-Li4HHycHUfZyg<ef5{0IZ!TDQ%b"
    "t|&YJ16T@ZgxoMG{3`*FmA08F{U1&WH`cT%yaxi5?JX4uDZB^*rDj;7T`9mT0*XwsrM4;j8UYh+hm0ybAOb+SC>hczycPq?T8RlQ"
    "Ln-_K0>H?yO&Te@8v#ap3z#W<3j$>t0x{buz80hc1y&#_ybuC5;8{Z<Df|io5y^Ieuqk{Q0^L?vQ#&cV4Fd3-"
    "VwRXGydMLk5wBS?s3<%D0&+S;Y}_gQBmxyQn1fm={0suDjKCE|DLiWe3|r46%qe^@0#s&Y3?eCfJOXSfAw-"
    "8Md;|g_>$zBfDLg|0sYsiYQz<+j0xU<MHf$;U6#@?3m>cCOJTn8Ws1bCxg(*A|0ux397d9w700OH4g;Js^d_)4alNchQDSRsenLV"
    "xp5GgzY14<=%>rgE!I}>^i*eSeD0+q=*oHZ#t00N`ZU@#;pyfFd*O{hUzDf}Y>WL88?6Dd3=0+t&zEV(Is6#^QEni4lDd}RaP7O0"
    "kqtSP)U0+PZuO@b*r908_HA%rRXDgs7X6B1)7d?o{iD<*O<(<wX{0ViXlEGaw`0!ctH@U|(uGXer=#9_=Sd=Ua_8bgdRDSQP2Vqr"
    "S)Xeqot0^7oQ_J}Eb0s>=fM6P2gd>;ZxmRZ79Df~SGWf4Q2ODX(m0@mCXEK4bT7Xny?c`ZOG{2c-=9fy^zDZDfRE?1FmDm-ffv6T"
    "pt(<wYB0>%O?s)H$f3j&J@aWV`kJO~1=Y#<haD!fnuD8VEPDZDuX9oh+{oGE;60!A`Gz(Of}C<0F8)BsZ{{0#ymQ)<LUDf~VIN+z"
    "JyIzTCW9|31ffLJN~BLYZKCt1ZQd^!Rlo3?F0Dg0Ohs@kbm>M6V`0&O@Cm^UhXP66c*Y(Ode1Ok={tm6_Xd|v`)>P~fvDSSf$Y!*"
    "NsJt;g!0(2L|HP<P;5CTQh8Y=}U{0jn>2R7uqDZB&%%PL#gA}M?a0x->3Zel4sVgnJ;GN~(jDSR^l-"
    "LCc6Df|cmlf_jdASpa^0xTjsnlmZ91p+LYwM4xsJTn7Biz;<oYbm@80f5%hWGVbAAp%w%Jt=+wRNw{RRw?`y0%C|I@<u6qNdj%$W"
    "=v@*d;tP79b)kUDf}V=Sd|L4Oes7b0;9Id%@!&A3IhwQc7^S*DZBy!OT+OTDZDcR${1^j-"
    "6=d&0y5TOnd>Qh3<F$O*l9YIC_DfHoicApH7WcP0u2gli&iN-"
    "0|MlLxm?mIJP87wG+Cx9DSUbYmfK<kYbm@*0uothSmq~u69O>+$(x&8<z4*<SpNV575*xDl@qsc0vP820M*r%HUItr-"
    "0uT+)~Tqds{QdfT=5Ays_N?h4%h=Y00ZcJ^$J#8SWplEO|mCw0zQCW`&Cv}T;~GwpjsviCp=yuem;;SNbLLp1u6h{krR29S0X(@6"
    "#yIq_5VC6kOD~nI3qnEH7EWb*XCURLID5%3CaXW00J2A)WtwT0LcT~|3#E!LI5lP12b276`dIsLID3TQ3)pwGrRvRKLJ_qw+|Ejt"
    "E(nFAqcwvF|ELAN=mc=NPGzcKR^&c2*g1E1|vNn0x5hf0+6d#^4uqVF9m-"
    "CNn#2szCph|Exkc4C%r)qo&gO&+yOwBUjhCDttos2T?qmyycYu`(~2pKSS)-"
    "1D11Yn6NybHy)_7Z0sjc^Ej<80E58Cx0*xnh5Pkv4T_=4D4J`d-"
    "1)c%64=20;FnmM<Cc4m?EXXK400K3XfMDw>JPHDF!V*>iDSSi%l;~QlS1G(p0#Y%|UM(qn3Ic=21jbe=yd47BT9@&bDf|)wU>LYu"
    "peejG0<4Hk@kA*+Ap+`@NF5L<Jb4173AGs<DZDcRt}KM3rYU?40*zYQF##!j7y@hDcxp*0yf*>>#Rf|`Df~bJie`4P(kVPX0(D1+"
    "q*E!p1_A>JZQ!OUye|V}08d#|ASt{X0aeVTFe$tu0z`o|&`2qKP6C=Vj<BXF`~d=OHo8h#DZD=dB1sRdttosJ0`oc+?#L;;1py7>"
    "6h$ex1Ofn_OKOHHJU{}-Ku1HWDLeuKw#X!C5h;8T0->ad!h|V22LjLra<0-"
    "TJY)iDxN0y}DZGXP5|Jtu0x3Kl0xd?N6`d*kCIaO|)gePEd@}-ttwtD(DZEJn3D`QI5h=WD0)pC>oK-"
    "3OKmt_Vh7p)5JOlv@CIo0H{00K8?1Y&)DLg^~>Cm-^QYk!C0%ZjW3<fE@1Ol3dG6PL1JOBcwCt3>zDZEPpVu#gk>?wRL0-"
    "D!iswgRZbpqL9FEE!W{8j>9Swko=DZD@e6N@QZm?^vk0wD)R<pe1_Cj#Sa%_CDOd<p`q*r36jDZDTOVj))Tswun?0_Fs%HcTlzH3"
    "C`%%5#V*ye9&5*T8j<DZB#$kOa!euqixF0;LLL+eRrs2m)jfldC}~ygmW|q&9#>Df|HeG>AdfDtwdzQ(Stfp((sk0<=nUtw1UKDF"
    "UUvb?A&KyoLf<i-"
    "o};DLfnkjiK7+ASt{Z0s=NBjN>VM0Rj<Ww6e!3`~U(A$JERyDf}D)17T}J$|*bq0<*P|W9BKm00T)j#3<8{DLe=P%C2G)DZB{+Uh"
    "LW#;3<3v0$VnN!a6CuCj($LLttQ=DZDZPwrc3iDSUDQ7P^d@Tq%5+0u?Z-"
    "hP)}f3j^iMMOMsGDf}Y=xCEOmDLf4VQoTt9i7C7T0;ZU5P2nj#BmxZx0-ZxCd<6rmXkw)oCn!7s0z%sfjMFK-CX)vLWos$?B>{xM"
    "OeQM4O9FDGP5}`qd;|kgJDa5$tMvf~T(<$lNthh`0S0CTxtVu2cN0Ne<p`y<HNF2^8E^pwFeAJ_10@X&3IF<yN&sE$y?DndJs#$r"
    "@rDC*fB*!X1qyIrz<{p+f8r;6f<J;^@mybVA)Imof?2E<h$%c&0){AdBZnuw4J08wKo?5@AP69gDj*R39|tM?9|?5y^tuPho!h^A"
    "3qVA63bCvz!T(MvZ~`Z=30XEh0s2t?AyY*;?=b|mKmZ2W6?&rovJXjMUI*Z~2nPnS21)Wi{sTbbTnh_d|4Nl50ZH=z_KSC57$UqR"
    "2i0_U1xcRYck2#x7gK!5-"
    "xOQ}0k%5{0|e{?Ro{Ol_aIyW0&WWcs9IbB0`*k__#RyWZ6*9c0(Dh@=?+{00<{llggIOR3D?zlasf}`Kei9rU|b0aRa>yZ697r_B"
    "z*!pa1>qfR3dys0h@7k51auB6%|Fc3Q3axzg+-fTonT8s|)bFpAQWHK_NUPPaRdf5-"
    "dIdv<ZI~4`6{^1zQeMKd%fA1ODH(+YUi|2Lit?^Y<Hn6)OO#B!5H;_Yhnk0jv!`seBg!e^sE?eGyLuRKi5aA$(>bTp|M1kg`SADL"
    "h>QY3CKAV=25d0<we#L_8_{fC5{CVilz+JO~04FbXU(DST}L?P!<D$SFK90t7=FDH|!g7y_M(5Tc?fJY513AkQ(8DSQ?Jw&0i@T`"
    "9al0&-DjB1S3vrveKn&_YEid>I0zsZB99DZD@eLP!k^JSqHi0unvgmOUwas{;$m0Cr-RDZCW{I>4++Dg0gnR2i>aj48ZZ0u&I2TF"
    "oi^Rsst|d(A*8ybc0FMN^yzDf|xta#^Se)+xMI0v&76fITTbKG~)Lw4f>c8v@S2t=k$Y{6+%92y4?ADLjAzpo9TRK`H!H0|l4Bh$"
    "&Agd=mj1LSYdpd?o@!S-"
    "YyDDSRRVCQYQ+ASpaJ0zg?NoGmH*lLBd0C}?acJW>M2k|r4kDtwm$xiF$Jt0+7G0^*cz$zUnG1_Gl?4H&^GysZLUy0(*}Df~MF98"
    "=ITBfBa5BLPH7qBkjg83J*!6lt3&JOKi!g@p_-DLgs?OSizYEGax*0w60E@t7&RDFPF#1cfRo{1*d_952+U&?>)6YQ?}Qyj}vqX0"
    "JqBDLkM8Qd)st0x5h?0@)ZYCR{1J0s@T6W-"
    "1XWe}A&;Q4D`6JW2vJMafQpDLgp>Y{~^dK`DG;0x+1ks*x!?2m(kbNFuf=JVpa10)eS*jVb&L0fHK_rz!j&0&W%v3ArgeA_79?Rf"
    "eW1d@TYoMTr(fDZD2Fgb*2OGAVo_0+8o<WrQg_909Hib>1pGuL5NYrD7Z@JOKhxFnNW-DSRjbgA#|bR4F_M0<^?1VS*|APy!=hsx"
    "%@g{2~Gb!pa1!Dg2cJL})4jHYq$l0w@F`V*)9>4FRP!4D>4eu>zE6r%}@>Ji7v&VuR?~DLexLHqk0jWGQ?S0+SVqk*6s<BLcHiG{"
    "p)jd?W&NYt9|SDZCy6sTxhKNGbde0yAi21h6Um0RnW4MX<OjJOlw=mm;MpcrgP2HZ_4tlPP?J0#r;{+p;OVRsuGObYLJUd<_Dd#x"
    "`R#DZEDlY1FL4h$*~k0#+0XDjX^QA%#&C4BshyWC9|xwWBd70RkN%ygvb)iI*4L#|Q=c8Tpxee{m12dwjhD)fNBr0Ytk12L#}G_a"
    "{mL0>D83coHB1B#;AH_W%G74J9!?9smMB23-"
    "FPme%SjDyshpasnpM12h<1?Fm;`R$L7LPSPZN0w*SXeOw^|Te4uiZXhWA9}Ot{9|Pp%^z{D-"
    "y$8Bo2DJze0rmg!;8X?!z!*92h+0rcG5jB9ApjtK34l_Y|L{vwfRsrO3#nTEN*4e73<dxKEnC)Ry8mP`YQVsMV*!YbxQMH`B7Y&G"
    "F#!w@1vsg60T*xq_yt4NA;Kj8`D(uekPkyDYpr|<hRHA|A$((B45(NCBjzxW3Je2$9Rvck|NH;~K%XbggLr=tF<1j4@s@dBEmwF1"
    "BnkclPvR$Xf<4WH00?|11sMdf5DWk2*A7<*l?-nNHUDo1Z~zAo0DK(-"
    "tqBeN|MQ#+T?vRHk%0{;zeCWZRecN9Tr~`U3aEPbU=V6RVBr5{sX!xqXI~AK4Fg;&Nu>b+FgaWy1PQ2uD*yfgUONIH3<n6;-"
    "nc(MKmPz|f+k4-j9x`lL;wIG1VRBwJ0)i+d=vt54Ro%pDSTuC;3~V0X(@b<0!5rORpBXoYXM>AQ86m~paLUR3nSGjJT(E-"
    "1hix+xK{%JEIUw;C@H)<0;)x&fkP>LAp&N!l_4uB{0jn-vcgzFDZCZ}@xq{OttmXo0>&aWX1pmp0RmG*c>^FRd>#VLhN-JODf|Kg"
    "W(1%LRw?`-"
    "0U8ss)GEAq0?mY`W#K8jd;&v)Mj%5eyq*FD;;xJ#DZCW|W=JZev?)Bm0*+jk;~FVEcLL33uXL9wJf8w&FshO}DLgX*12z{0K`Fee"
    "0<A^4(L5=9FakA!FoBpUJO%>6>X4x(DSTZ5knE;`87Y2O*%ATQHz_<)0?Y`GwwWpXF#)z!U|=bD0RsRW02A9HDg1E*qX|%*P;MwZ"
    "00MR;Z!$|MyafYL2gsRPhbg=l0co<1W-"
    "0sz0wZOH4iPE576NJ#wIetw{3HS!Suje1DLg^~8yuu!Iw?Fh0+V3E6}Kt>TTP+a0C*|<90Ccw(M}>Md_n;pk)=&4JO~0)RagmDDS"
    "TrBtTmM>?J4|Z0vmyi-"
    "M}gQ7y=C2gi}~4{G<Yi8mnb$DZC*9cCiYg0VzBK0yGUU0HrB>Bmzib4@?~?yjB9TD7kKiDZW{4v;dnR000{R03^LwlqbF=L;)ecK"
    "QVO=Bz#;41qJ^>xsU=MU;$jy3IG)~B@O=%00f|b4lp9TJPTlOa9I8tw~!OLm3*_kUjvoZRbTxO009U90a@>_oK*_}FFYLt9l!#}0"
    "0=;Q2MJhkU_dhfe&Q$f13&!xE&u=^Ap9RK{9guj0QZpJ$(!7PTmb}mHTCuXK_;9DH~v5TfFt~0Cj37K#{wX$CwihM1R+rW1Os1xT"
    "mS%;EWctlaaRdYxFS706bKUr)&C_HZ~+$(0e$ri0|52^4GaYVEP#Xkd?^ZW*j!gT4Dg@-"
    "{@;?K4hs$Z1Rn+38aa`l`Te^hygmUO%PYPQ2QUBz3=e!00RjOD4KI8G1Pnj}=l~3$eFI!TDh3SzC<U6_%{?eYoC#G`R#brmpOCw`"
    "o4b4+2v!Nbt^bJ@5CIVooH<<)4KKe&_<#dJEnp7^5v_0`;U@n_L#WULB77nW0N_~GXZZ^fV0ZbQ{31OlKOsRV{{?v<1Y0D0Aprmb"
    "2?_lFd;<YQL{wBD0010l5+DEo07n4;5F&q{iI)^5{8$DR&<(kro4<D#BK$f9EUHT?|Fr=?CVrm@0U>;!1PFkGJ>W0@B0M_@+*Vgt"
    "g%-Jyn}6w+BK*GuLaGV?|B3=9z8V7wF@72OfK>?uU;l_&Kp{ds{{taBfB*q-"
    "0w(Q)003Q8S9AmbNzx=sf+Qd}{U0bUJ^?@}Jp3Qr3I6}H0lWzTKoCF>GCc(#A^b!Gytx?@AOIu?bq1mkF`3+V>k^?<1q)jTzi<9C"
    "ev<s|CIFMYoGk_||2Rovw-NvVf9q9M|6CgZ$=#L!DLeoHq!C~N+yem(4GRD-Jq4x&X92(f48UFk2w*?}1secuqCW5gKYTd`R8Ub-"
    "JOnwB6G{L;5DhyiLjeDY5uN`yHvJ#pb^r(<3_}YeDS*I0K)3*S!X!=NBy}Y~2onZT5dbb0m&u(ZBEBLuRc90haN8n@fMQ)kSA79!"
    "01I6Kr6C1BTmf`dAOHXW004yjA2nRn0h@Uh6MnlDg(18@1TT4&54Ugve$CaDA^%wI00bd`H(&opQotb~S^@uEOd=w&Oc;IBU48+{"
    "FDE<zRJ{ZLiXpHG03^I10VOv8053cp-T@frAy&D7fDHo=Au?dV4u01FR3QR85C9Ap0w-"
    "vqJ%S_tcvn~;fBYXI{G0)vq)C=1epQJDA%4Vpc_Vzp2mt{Ifd5DFU;zUlBD`J%2-"
    "PJC1ONRbC{YGk@3XxDsH&>}B&Dk;d?z6uVsQUl9svN_mgIgR0IFQ+BISw{B)&cX3NgMO#sDM!T^R2KIDh{f0B|BWqbGcbAQ1l_$p"
    "8-i2|z#$69ppx@FOR3A}1gK00000gd86r2LS*HU)99PnJ4^$19b+unU{AZe4hn1DgFOo8DIfK{+;&?T-"
    "70Dj{!)Kk0pEo3jo+$R{sb9AW8q9BzD$t#az=aJpc}00l%5todJJc0ni~KJOd&;U?ESB0s{#zy&0ti1z;t-"
    "AOc`Oz<|mke4qh)f<K~M-"
    "~wD(aegM9_3<D%{U1Fb4gMdr1yc$5kN<roPyhf1kV*wf{@ZRz0dxrq6#)SF>m0e4TYq5}#X(Ff1l1oE|NH?Uy!`@ilmP+)C;cP%T"
    "?>GH3kn2B0XfhEJ$(BK++0*tQV)5RcX@RaBK%+jH$OKm|Brq3a5%hPE&U%Jp8tYA{X0IL{}CVy{2wbl0U(|U0zV)C00000oV_0gB"
    "s{+-"
    "KB!0mA%8k|_Y$1d3WXtn`y%=ITQ}hju$&_NJ_3~$|LOx>)dV5@R}Dll1A@Rn`3PvDC;U@Ch+1FgS6x*K4I;~3%Oxm&0pye+{5vOn"
    "0Rd77d6#_GB6K_nDXFRK|6c`g0U_`Te(MbdI((oD*WSNBzyJRfaDqLM572xCA$Xt%TxJZ(`@3zo2|!#G10gB^@Bc$n^)FxwJNzG9"
    "0R8{cA^g7qKk$S4B0M1pbaebwBm;TzTfWtMCH&t3RsSd_UjGmaF8m*S^H}vKJORA_00+Q;+a*e(|FVs`!XO|3fBwF_|67@400l53"
    "J)Tt}KE!Za13Z8SrG5d`*bFZyeVva7SONk8DtrMUA)x>a9|O<>^uP>2eESMqTv%ZADarl2cDD)XBz(OBHUF*=P$v9kAvh*5{a?qO"
    "_23OVft>XPR|bAk|ErC$B7DFJS)sy}bPBoocQ$7VB79~8DJm+y|BX`r7hpL3AIg0R4ktVT1z`kzLjS9ev3xlRS!07;5&%!qC+mYg"
    "CcMEQ000000EGM>1qc9%kr;`QT>b(74H0xb0!fh+OLJY*9RmRW;7KF+r~-"
    "QT;vf}%1LeRIunGb>@1h`Je*v~60}lZRU^pQ?I8|Kf1uFo2f+R?yBz^HzLBIzteE|%<3kqxB3*m_c{tJ}=DE(hJ5yAkds#pOhJRB"
    "qkLI2;7BP`4U81DlqSYQGM*nSKVPyrE|_gxP-"
    "0s#Nvy%iV^Cm1y;JOL;F0Q&#}z612dA%B6Y|Jw`?d;tIhdH3TWRe*qizywQ<BuIiJff!*JR6qa){|UG76S<YdB>bWwyh0--"
    "#1LE+BF3BoEg^g&LI98?5<vjEA&{E_|C(|N37jJ#eImR;4%#E?q#&AH1q%ZJfO!7|kPF`W@8lK6T_aXq2^b;&o)!=b3?Bs`2m=Wv"
    ")&Ko^1)xX_69YBQs;a01TmfDcBuNYd0TsqdDnKG6<@z8Zy<jSR34{*<0TU1-{JjAP4h;=2zXRrg0{kVMH3gB|0-"
    "yj4pm|*pRbKc1LlH7Z7jPqeX7zvl<0%0BCk-"
    "<E1SdZMBPl>)0^5I{Ct3Fl7knoI%mGV+CtfF_APg4)R&;bkAOHXW004yi9}z+pkc26Hy4hXz<XizFefA|?_uK*q@c&%_BYMJBs3$"
    "!D1D^pZRpAkZoj=?G1b|ggRSy725`!5efDpX@E`0&kAPjv0sy#da0V-"
    "A90x16gAXO9~4*UQCs#W9wD*pjMRfXOcff#)IA$0Eq049)k$(<xi{s09P3@ZZh0j7}LT>}Oo3ez=NA$&jq1prWzTmd3~L;_X*A%B"
    "|yK(bx|(4>DMOI7s(4(}&j0Y@Q)<y>4H0tx`Zu)8Td1O%D@f06%5o+G{_!U10i1Oo7V36BxW84FdZC_Mq3d<g?eRp<a%?|l<wAx7"
    "t%Nd#B{-T?-"
    "X{TT}cFF(Bm<RJ}WKinOEHQ)gkDg6MoAQ1fo<1PIJkS+WKAOHXW0000*000yLf)XQ~I$7%hBfR2R>%0LGwXOgH2a=TB0U<!0Av~S"
    "}^53rB2A=@{${GX?5knfWkHo$Kp_E(&0YWm82)_kDDyqH-"
    "1VG&hD!vT@Al(f>4FdrX1VKUp+}|Jo0000007>i{VE|{p(*XBV1OOnjJpgEb0n!d2`~iRQNRbpHoS*<|RRsx&1_4Q&*d|8~|NsAc"
    "Kv1>+2?ELg|1QZ1|GocvrK-H@3<LR}oa88A|EFJUzcA}-"
    "{{Tsq0ugjc|Np<v2>}BE{{iA7ED|ii|No!wN&;%?4+6Gt`x$F&|HnTws3@ta2?GD~|6~h||EK?ZfBf$H1_5?rJ0p#ad<_W&6@K3W"
    "07@byk_1V75du_DfP!s*6`>Xa1S<pAQ&mL(0U*D81|R?c0000!JOEtBA-vq2$pdl%C-+;{T>%g;O;txF{8ju1Ag??C5hhalKb-"
    ";A2?7NnfIlI<Jp^0<eeDS$JzfGKIGO<gk(5My0SKs|0TlxQ5C8y@kX!=`zf$t4zW@gUHbGLhog{zvv%mi#JY51Iln+UqTmt|JpXU"
    "h;l~wxyf&w{Ck|f{vzxO~uR#gWACJmB(1-"
    "}jpbN&nq1Ox#R2}vT!oCyIhYyJZgcLGR~q?`{1DhdEp0RRAkB;65UA;Duu1ssqdyF3OU0000008Tvs_6!3dfLQ`d0C4goDSQAR{{"
    "a926@Z|9@fBPrT=OS90Dmb20PQC|03cie0R;e{ohp0)F1!FHJYRePSo;tF00000oxmC(000000002y001BWFaQ7)!qyT2EIt4NFd"
    "#R)0T2g(+MfYZk{}=#JOLO7fFhj%01N{l2fP5?9Y8jG0^I|EAPheO0e~bdy#azOJ^%?2EIj~7AlW^k0y6yuNDPBJzW|98BrN>^f*"
    "^?e1ie3yAb7k2o+(j+AZT3YzGsjiD?b20k{}>Hya6ESd=4O=001CQ{0Ja_0RUz#y%qmn0hbjCLpLM7yR8FU0RvJe&<tRhp8;NA1b"
    "+pBnj|Ye91)N#J^&PyEIj}MEqwrBDE$oATmb{b$&nnzL4FJIHCzn?vN?bb=y;wDT5w$jqF*yGs#1OdR8=#+0inPrJpe;p0fY{B1R"
    "xW_!u3ad2?5OlD4@O<V`E$w0um)b(yS#uzf?(l4_pN)`~w40(f}xc*`EV@W1d|Dq+J6*o(YlBTmu3^_5cjX-UD(4UkN9f7bpAyd?"
    "NuY8j@_?3l&@i0`hGZU;)1mjg5m11Hux(0iOv}T~T~318=#I3m5l)12#4NTpa@@U;-"
    "u(wVWLsf<Xk7Eq)u2C@cR10F#6)yag@)1xY|AExZ6NeFm5;Jph6&{s2&tEIj}rF1-hkEPet?5-"
    "h$X5x^{e07w!kEIk3BCw&0(d@TZrkrd2>ejk+)UL!I-1_{jizCl?0d<6j=11ND5!i3fHUIP+u5kbXRp97^0-"
    "x+{O0wj6@C+40>S46xSEq()uAS^xvB9J$H0yBIlFFgYgEItDekuLoNkSaU?0fdPVB`UlP3T_#Y0k-"
    "Zy2vt=j1<_qqBoR(YL@{0$S5zH>N)RP2{RTuk{01(43=%Cq2LzBVd;%wZFJlk}0I*yW0@CpU2w=W1Yh!+0CXfz~CNn8K4lX|k3K1"
    "nX`~xlk0K5?{{t1#qHa!vST>*R%j1dw5G7<gJ5ub$s12n&DSQrI<C-a6N4t)lcCp``Qd;tRSm;o@g69LVKd@}=Z&)^Jo-hDF_e0c"
    ">jCRl<cG}b|00aTPOd<8T73orc+1S~xQfDAh}d@$WVBs>2H5yT`sz5yZyJAD=mExrbzkUW0?V3aUBJrN-;JPj@V5TPi%4;w-"
    "fw4EpX9iMyYXh6PuRn43+0ZI1=F}*PpeuE@?4EF)3S|A7?09HPH5h=X^?cGPHo<|WCGyMqIEj<b$FMR<hAgBEw&<ryIlpM*CWD-"
    "F62=x_}MgKN{1}uOEoc{}OSl|Ns00Mf}bPTZYtW1MIBnJNp_an&wEWr7HC4Xac3jw)(NnNkGeF60$oV)`S`7>z~G`s-"
    "_eT@zO9{E2>fFMbq1^uGl2mu35A|}uexSjh~5kNcy5V=Qb0tRTDw*U!!V{-"
    "pZ(y~p!1Z?*9003LxkkJ1Cexf}<1JIuBR~!fl1p&EVNdqKkH(lja1s-Dx1<B1JdEQ8#2lWG3lmt(#-"
    "2e@US6=~LS6B=a1a|@=$bvYCeGOwl0RCL>0WkmypuhKWa!4WnfCPDvA3}Nml?)34Ac8DFSiJ><3_l1-"
    "n1mz;0MDcV0B#xpKm<d80w{n2sC@%+0RV7Z4+5P|1t36tB>`2`4Z~d(A`X})0DKJzbzfkM|1}X10TwVpeF2R?00;g6P2Nx?Fah@N"
    "UIpDX3`YY!xgZSyAe`3&H9sIP`~Xn@egCao8$$s92eA%27LX+WApMOcTo(l1TuUJj)6IStkrxOB19l>jkbnuF8DE?<T`eOS^(YCS"
    "A%6fqTm=HmSYQQBd?5i<)z{p71p)a$5A>cfUsw)b75@wiL=L?*V+>OS9e*Nif*?Sj0biqod>H~YKqEQ&y#-"
    "$g0RxGhLLm?WBfKI8^(7_$7RkR!0^be&0=#@_0q58UO}_C~oLxgr5kiPac)bJo4I@tue*g=<H5FW5C%IjG1Kl_92muAprC!hkQMK"
    "lM2iy#c1aH!_anJyfe-&Qem<tI}!U7Ss+l+oKQt}931^-"
    "8(BuxOY0eu_w4FHV@00B$Fc(cC&RaLbPClCKAJ_LX+Up3tf>I?(CF9R18{~6D(Cw~I>3b>yWKm#m%PhL|{#a(^mA$}@?7=8&QH2f"
    "LA6$1MG3=0FUW&j6Bm46ji+)xe^e=ZTV?m(Xj-zeaGCjl`4Dqx=xUvNTR4;@bogPdyyRn;wt|2!d}0bD<P1p_4~2n);r6o6`c|C~"
    "P&fo@X~3~qm2Rn;e68+IZJh9p6p4+vl2@BbY6Gl>E?fS)maLt$JK0i8h^kiARw5dn`OT{9aDL%lVH4FeWmaR3BKpE>=a{xN+GTPu"
    "7G1f1Mbl7vdAeg%1beP?zLGk`9@pBrCra$G?I9ZDBaK)xZ3$qWYp&%I6)Tw$IS4P$&C0`UMiK{vhy$xVHyPbhpF1^yBFQ)mQK0G<"
    "_ni4nla1NS4XfFudr3jv@13AtVs08O7U{Q}$$TZy#_p#@BQ1qs#F*4Y05Km#;D3ru|lSPF;O{@h8u9RpYr15Yk~z$QqXFMNS9eFn"
    "7*8z_DTMHvED0x+K|&5HsKXFtvl=g_bXe+d;I7+l2#Sc1ivg$*>;UL$1G4vz}?Eqnq4NiwGx1qgf-16O6%82=hvq5n^P0K8uV-dC"
    "Cod%jyY2MY!EBdOef0##qY?|&kH@<^g2Df}e?o>Lz{zbn-"
    "x$$SL^tpGFu*6y7J1zbG=pFtfUD7^<63>#e$3Epik`(B;Is0}Oge}!Gw6fism14+CW*Z>Tl71frQ42NA|5DZVBjrRz+UvWK75Z)!"
    "#E_@{du2p~pXur33V*kBCpxrfM{y|swy+OeYUjl+BO4_6n0Mh|hRMK5tU+w(00a^76<6gm{c?@5jzts$924eqr5jbH0Kwy4FNy`8"
    "W1piLSAPE4#o*6YS3&{Tpst-$mq-"
    "}mNSAKXlFFg*T4(|<UzHwYoy$t}|QwIy;{{oLCR)7RZd{Y6@*Vx*9NAwNvO`S(r29W<GT&Dqm25_04HDXwulL9Jy5?l)*ydb|fTw"
    "ViSD<n!FiM&xR0RYZiO93QFoE#E?7u6wwEB+C5egRK(4v~B(2`$uBUjMYfKEMHNz<e<SU_!}5|5#t+0wSor>2nPC1SSy_K@mhjd?"
    "|d}0{_A(ltM@V{M`oA0CK@(Ov>bi3>OI%RY67nu}}__17`@FEeO)HA^!-"
    "#26WH|X1*_6R(t^f0j$6dEOp)h08nsHQ2&SkEsTT~pHFgg;SA#hLxK)4kcoYq?+932-"
    "2a|w>j{7c*`9YP;s^x<s>A{;!$K^c6JTNtCj@zeIv@iwsQmv0>i~j&CwC&~5`i9b0f=*)|0?}ImI0@zNF03&16&1K0I+Q#2q1hRK"
    "|WOsF9QHC&;SiEeFJbI03ZebFM<jvfFg*V6LNA~UjiNw0wF-1c_jb<4GsUxF?fSF7=xJqVGxavk6a@I8J2+=7-"
    "D?|$pHX~4BG>>@Cc7U3Vc}-"
    "!D0I@{2v4WsgMszkz9QVH4#MR1^>HC0S_1ifP4W6HYA9^|4tgP0UVH=@c;@2hYcm>0BW&B$^{Nea{vIB=g}7b#ZU^QP>Q8|1qs;D"
    "(AfVbfCD&y1CZS<SPdh@082;!d^da}0snRbJY6Lq{Uu5fzau1hk|{hAQ2$8)SG*el2PN(nXn{xg0S+yU005Tu))xQCScDx|07icY"
    "7&sVMhy##|C0GuTd=m*=)<j(YwuEfJ1~Mpr5o1AN3>yTcKs`X=aJzp4P=YNFS2t@UUH?pd3)Kwg1K9tDKn~<d09U_rSpOL#{UvC9"
    "pK^UK2T<Js8PEZBUNZ#^2LS)YF<ws;L;Oz#^Z+x_7)&7!B0NO^3Kf-"
    "=7yrp<00v+H2YCNM5F8j79RC2AhlN;(g`By5Egisr3n;eky*u<1L(GvB4PF~nWf{N=1hT%}3BU;Eo}DY;4l~Ka4^x6OI1evj5OP2"
    "U1^)oR3@pF`EPWABKmY~*p9dJA0UCgQ6+uY=09-"
    "45QGom_Tt#0OKmoRW7X=M3%P;&N0~T}v@sw_z86^=w?F4cp1I+@)L7uaC!VHrSqXtqS1yaDa=0FHTLt#Px1R0$Pm7NI$Urz~;07w"
    "7<b>^ZNTnh&U%>bySq)M(NBwu~hQbrBij4gc)84R-l@PH5H-"
    "D_NZXW(67SNs(O3<5?#7L);;7YIqsh5u^=IEcasIDP>^V+0HY|F;7x075UHZ{h-S4GWJMtjGZ_o30jII|Gk^RdtL2P^AJ*@+2S-"
    "B>X@I|Azq-U;!3jSiE5c$^Rg=kOR4poP&H}1^<-"
    "d2mq=J=6xgnM#%k&3~m8%<Tqw~8wt?R)!+ZYScXMdhJ}3vm_Psp|Bu)P09Xw*egXIZTw4sf#0<>$o#q$!AP8e%RbBlvl_-"
    "4%99=V@eLcZ_4}g7{6eGPZ&3pj`0L|bG%`gsBT#*}qPzlF~ffPuA7<m662sA(dE_?z7{CNNYOkBLBd<zLMkX2v*y6_E%9Pk)_Csg"
    "1I3=ad9G4Kn@2cKO9CDsmKjVxU`P@QR24t<5944VP|<VubcgUxhwe-"
    "0O`1_jfF43B>o!2>}JBbFf}GIjZMeI+kM@&*5uEHDBukOF=U2L}vy2mJu^un^0z5VFPH70h21h=CstE5aaI6%;Q%1-"
    "O6@!uC~1d<O}Tkd>eRH;@U1PzZ&63tU0~|1Z2HoMAu!2mh9YOdte8;P&p_K?Ghw7m%Dm1wqM;C;tEgCK5pSd;tkzb5dBc08f(SNt"
    "OhD|5OzrJX8dDA?XPK1h9X}RV||rU#bNH4ii!!495jQ5Me+=LI0&uWdR7xd}W+L0}&|@12M3i|D25q0B8)Suz?LulmGyBR$PrPJP"
    "r)eLk`44JR~>wL@`p((o%grGz}z(-"
    "1`Vv>Hr;)7<VxU$zq=)8~?;1`Yjj%pU*e|C|GI(*r$eA0@Qs0RuRN`0sp5!Eh~Hy0{~*8Jpd1!lLB>DSlH(r19&|rN}9t|0U(b2a"
    "UniMk$e@w))jo)63^P^mLz_QpbHEG1^xhl2rO%oB!3-n-"
    "c?+Y0|HP0>6RoS|0shESAPWn0ptt=ej|d8d<Ov&AOYOI2aSym1AhP^vRh1&BfeYR-"
    "(GzH1PS}$y#)yk2VD$f18Ag2O_(Ga0y)&zd<R^w1{;$kb>=}3P*8jUA@Mu$y#);s1VIA%0N@3OT?wyRVANKA1Aqhq7MLV{QLuxY0"
    "Rkpy+?phQ*<fRQ0Rn<1K--$05o2R~86ojM91R!Qob?7(RZIYRkOxVapKW*d6<h@oeE(eqc-"
    ";k_BYhy2o)^H8d;<i43c%Z*BzW8hTwMWR0Wp`JBZ(!PCjkV2Ta%sv!gzd*0TW~a-"
    "zYo;Tmb>V0#28o6%936o+k)nz5xn2d=pduYLX;<)l?w?!sH?RK@vcPBEM5bRdpf#F#w!vB7Ht$Tx$mW05OnINt`72Uoke_WuFNE+"
    "?bvvD1r?S{06P1h9SJ;e|y|l)w~0IC0zxeoh1MaN8AOzB?2l9Kb$AM1Oo*10u)3+lteE5AGzLf{{vq|+9)S{Ed(fvSJ(Xj5S$Hvr"
    "QBzgCp-zA4GX_Dade)Z4RBt40gzocmYx&10)7F|gaR#>Bz}+B)}9jy&|E3JcivOpmYf3$qKj3P{{Rvo0p*q?wVa=P0|Fzk56qjK1"
    "z6?29ov|m0Vtw;0U35W50{<|78QH}2Uv(@W11us)*uLcEnX82=w46O?!7zkU1MA!h%6#LB^A}&O<W~@Be;UTO-"
    "S6nPjGX+S1erzl?|^5zgGk_Kwd4@?hY5p$(=<|d_{g2i7mco3G2Qe0xS&&(S83*3{SlOegg(%eFZdLDUB_hGn`9)Ez5W){Rw!S37"
    "lI300HZiBz(1e37#Y5mYop=AwBKAd~se2q8JSWM4SsOeGT^nfdLH1OrD)<RGw=BC@MS*e?JQem!1VBGytStH;+ABgMIs4yagF_5Z"
    "oKQVF3VOTc4c=%3T$73?CCf=zeY8)Se?mKwLj0J}gyL2#Ey_;e1b?B<+hQJ`w-`+ynhbQT;>SoC5&|)SHu>F(-"
    "Wp=iNgIzXeR|nVti3UNe0LHY|Py72y3B4V)Jt`6Mg8MHn1>0RtF;ePf;^BEBe;R5N@68Q~6_o(GtgeF2gu{s}IEd@}<QumOLUBqI"
    "Gz2AvBM4o4fGo&}3w4FiJRBVc?ZoC^XL5DJNzzJ<3@pAA48ot`@i;GGA+e5oY7CwvPC3$YALmn3n$AP5zoTi5`3Tory<oLn-"
    "z0s+7T4ZOY`n4X^<2YK7QXI!5Jzzob>6MhSDaJ@lbT&sK~yg>r7kP9jBB>z$rH3bYG0+53xa<ZOrTy_nYr4>L}emw<sevg18e0P3"
    "V;tRfyV4c5_Kx<XL!||5fW8N>bnVu0op1(OrTb-VZuy8a#4yfFcoE^S#05E((eg}dn4FmmN1x@R|wesG*AGF^`*jSZ*-"
    "2^~f*PVG|GJFyNkbn*RyluZbkOMhgUzpt`1AJ=`qCq$T7zTlT0|uj#kSjg_0h26!07NT%00II4L6S%i1wuR$01y&@JY5ZvJ$(QIE"
    "Ij~0Ex!OkfFvvb0Z0@nEIj}aEI$BAASo;U00|H+y#bIe{Q)33{03eF03a)W0RfUkD}MwD$Rs&D1Ofv9B$9+H{{Ru9L@fLPEBy%h4"
    "ik}>UI8j=yrBa50MJ7x6~JLwkzGwnF8%@#AS=EBNSG}D21pVzIs61Jd;=0dXDWOG0{Z|Vkds~k5UmtJXXgdU(tHaden(VYoL?@y0"
    "WCfWM3gQ)0+K5~0+5nKIXnn1`~on40SS>LIs6A*9g;e{1upyt7zY4~5dkO=ExrU2AUpjENh|*c0sulSzX(CXkU6{wK70v$Z#p~yF"
    "1!seJPSO04K6$geF+3Cz5s$GAPPJTF#G{8y%3N*eF%Up{ssvGEdK#Ol1MrH5+DJ627xa<1%xcU0DwAt0s#X6l8`$82?GEkE&mS*A"
    "SF3`1YIYREWZH>K_)Hz6aYJZ21x)Q8$1Or`~Y4VA|WX}00H;_25=I<av{Ei0L@*2at;^rBs)9<F1!RTJrY4J{RV+8KM{#QCOke45"
    "FjnQ4J|$al7u@v2rj%9F1`d1k}drWq7VQ800000X#iLt000000002y001BW00000008Cy03ZMW000000OkMyAOHXW00000<^TX70"
    "00000002y001BW00000008Cy03ZP1000pH00"
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def replacement_stream():
    result = base64.b85decode("".join(NEW_STREAM_BASE85).encode("ascii"))
    if len(result) != CHUNK_SIZE or digest(result) != NEW_CHUNK_SHA256:
        raise ValueError("embedded v89 replacement checksum/length mismatch")
    return result


def check_original(data):
    if len(data) != ORIGINAL_FILE_SIZE or digest(data) != ORIGINAL_FILE_SHA256:
        raise ValueError("client package does not match the exact v88-audited original SHA-256; refusing to patch")
    source_export = data[EXPORT_START:EXPORT_START + EXPORT_SIZE]
    if len(source_export) != EXPORT_SIZE or digest(source_export) != ORIGINAL_EXPORT_SHA256:
        raise ValueError("LoadingWord export differs from audited source")
    if struct.unpack_from("<4I", data, BULK_HEADER) != ORIGINAL_BULK_VALUES:
        raise ValueError("unrecognized compressed bulk header")
    if struct.unpack_from("<2I", data, BULK_HEADER+16) != ORIGINAL_BLOCK_VALUES:
        raise ValueError("unrecognized LZO block table")
    if digest(data[CHUNK_START:CHUNK_START + CHUNK_SIZE]) != ORIGINAL_CHUNK_SHA256:
        raise ValueError("original LZO block does not match v88 export")
    return True


def patched_bytes(data):
    check_original(data)
    stream = replacement_stream()
    out = data[:CHUNK_START] + stream + data[CHUNK_START + CHUNK_SIZE:]
    if len(out) != len(data):
        raise AssertionError("patched package changed size")
    if out[:CHUNK_START] != data[:CHUNK_START] or out[CHUNK_START+CHUNK_SIZE:] != data[CHUNK_START+CHUNK_SIZE:]:
        raise AssertionError("bytes outside target chunk changed")
    return out


def resolve_package(root, explicit=None):
    if explicit:
        p=Path(explicit).expanduser()
        if not p.is_file():
            raise FileNotFoundError("package not found: " + str(p))
        return p
    cooked=Path(root).expanduser()/"CookedPC"
    if not cooked.is_dir():
        raise FileNotFoundError("CookedPC not found; use --package with the exact UPK path")
    paths=list(cooked.rglob("HUD_Map_Maya_3.upk"))
    if len(paths) != 1:
        raise ValueError("expected exactly one HUD_Map_Maya_3.upk, found %d; use --package" % len(paths))
    return paths[0]


def write_atomic(path,data):
    tempname=None
    try:
        with tempfile.NamedTemporaryFile(mode="wb",prefix=".nzqq-v89-",suffix=".tmp",dir=path.parent,delete=False) as stream:
            tempname=Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if digest(tempname.read_bytes()) != digest(data):
            raise IOError("temporary write verification failed")
        os.replace(tempname,path)
        tempname=None
    finally:
        if tempname and tempname.exists():
            tempname.unlink()


def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--game-dir",default=r"D:\WeGame\逆战(30)\TGame")
    cli.add_argument("--package",help="explicit local original HUD_Map_Maya_3.upk path")
    actions=cli.add_mutually_exclusive_group()
    actions.add_argument("--apply",action="store_true",help="make backup and install English asset")
    actions.add_argument("--restore",action="store_true",help="restore verified original backup")
    args=cli.parse_args(argv)
    package=resolve_package(args.game_dir,args.package)
    backup=package.with_name(package.name+BACKUP_SUFFIX)
    data=package.read_bytes()
    currentsha=digest(data)
    print("PACKAGE",package)
    print("SOURCE SHA-256",currentsha)
    print("CHUNK OFFSET",CHUNK_START,"BYTES",CHUNK_SIZE)
    patch=replacement_stream()
    if args.restore:
        if not backup.is_file():
            raise ValueError("v89 original backup not found: " + str(backup))
        original=backup.read_bytes()
        check_original(original)
        if currentsha==ORIGINAL_FILE_SHA256:
            print("ALREADY RESTORED; nothing changed")
            return 0
        expected=patched_bytes(original)
        if currentsha!=digest(expected):
            raise ValueError("current package differs from both original and v89 patched state; no restore")
        write_atomic(package,original)
        if digest(package.read_bytes())!=ORIGINAL_FILE_SHA256:
            raise IOError("restore readback hash mismatch")
        print("RESTORED original; backup retained",backup)
        return 0
    if currentsha!=ORIGINAL_FILE_SHA256:
        if backup.is_file():
            original=backup.read_bytes()
            check_original(original)
            if currentsha==digest(patched_bytes(original)):
                print("V89 ALREADY INSTALLED; nothing changed")
                return 0
        raise ValueError("unknown or changed game file; refusing to patch")
    patched=patched_bytes(data)
    print("CHECKED: original package/export/LZO source and v89 target checksums")
    print("AFTER SHA-256",digest(patched))
    if not args.apply:
        print("DRY RUN passed. Re-run with --apply to install. Original game unchanged.")
        return 0
    if backup.exists():
        check_original(backup.read_bytes())
    else:
        # Backup is never overwritten, and must be fully verified before installation.
        with backup.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        check_original(backup.read_bytes())
    write_atomic(package,patched)
    if digest(package.read_bytes())!=digest(patched):
        raise IOError("post-install readback verification failed; use --restore")
    print("V89 INSTALLED. Backup",backup)
    print("To revert: rerun this tool with --restore")
    return 0


if __name__=="__main__":
    try:
        raise SystemExit(main())
    except (OSError,ValueError,AssertionError) as error:
        print("V89 ERROR:",error,file=sys.stderr)
        raise SystemExit(2)

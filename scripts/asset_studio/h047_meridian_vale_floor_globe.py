"""H047 • Meridian Vale, original living-room floor globe and tilted meridian.
Physical typology references: Replogle Cambridge and Columbus Rosenheim.
https://replogleglobes.com/product/cambridge-16/
https://www.columbusglobes.com/columbus-rosenheim-illuminated-16-inch-glass-globe.html
Coastlines: public-domain Natural Earth 1:110m Land, v5.1.2; simplified and
embedded for reproducible offline builds. https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/
Public-domain terms: https://www.naturalearthdata.com/about/terms-of-use/
Upstream SHA-256: 9e0729ee253ca7d7a5c4ae9395fb1902264c5377c52e224d13dd85010e2835d9.
Earth's axial reference: https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html
Physical coast outline illustration, not navigational or political cartography.
"""
import argparse,base64,json,math,re,struct,sys,tempfile,zlib
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,png,solid
from h002_boot_jack import blank,close,flat,material_beech,rounded
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle

ID="H047"
REFS=("https://replogleglobes.com/product/cambridge-16/",
      "https://www.columbusglobes.com/columbus-rosenheim-illuminated-16-inch-glass-globe.html",
      "https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/")
EARTH="Independent_axially_spinnable_hollow_terrestrial_globe"
BAND="Continuous_half_meridian_cast_bronze_arc"
FAMILY="H047 Oiled Hardwood "
MAP="H047 Parchment seas • Natural Earth geographic atlas 4K"
AZ=23.44
ANGLE=math.radians(AZ)
PHASE=math.radians(61.)
AX=(math.sin(ANGLE),0.,math.cos(ANGLE))
UX=(math.cos(ANGLE),0.,-math.sin(ANGLE))
ZC=850.
R=175.8
RI=172.95
RM=187.5
EXPECTED=25
LAND=(
    "c-lpqd#q*GUEkN)`|R_+?>l$i_KY3Bo!F@x19>O}3JCHb0iiaOB8m!aB`B||QrkaJ5ws{((}MV;fkd<j0fB%iG-?&Qp%E%+okVux*hxGdkH_"
    "PA&wZZvIs2T|@AtEIV6N_*$6kBwwSLd<@B3T#7eg(y!rK<#UQXj6UXNM08e=?+^)S=#-ww;T9@-ky3?G?%cX=Z&b*%^ov8B7}VMo`Gg-NW1m"
    "GJuF@0M#}9-CnhgYMpqW&B@p65r6L1I?9%BD_g=t!TbA{hkOp^L}Xd(Q;k$tZKwwoW=vqHeh^R*Nbpg*SA6$Z|eJlm}`cdHUG%`zm}&%&<xY"
    "~4X(x5*ZOB#UrTq_!fN<J`Nw5V-^}AUepTyfXuhj)p-*{;8n>d)I~rLJ4b8Nwxf-FX&zisXp2f19X}^0~|9+h5XQ5AXJ<0Qw@s8%ZttT$^+7"
    "08lrFE=p2dm+VzMI7(J>@{}29m*N_5WD+{;Aej*S(vS-1^LsY5r1I#_?R}$7jN|xDiJ2C&Om=L5*!`jT>6wU0UHk4?T@&>0J^2r{-QDr*?Q)"
    "JAP2t-me|JQ#;r}N`=Py|9W_{c6vhlyI1-N`rHiOd(_pr)*IuajGo62Xw0Urw!<R!n0Y3BmT^VzExVq^t@HGGZ0rBi`u+ipUDe*7)cbdYj_%"
    "1dcUQm5xTf!WlIA9_xt?5T9gXm$X6owtmezSp_t`c&x_%ygEMrG=*7OYDx2n&ZT1QXo+}7IOuJ;}7ENb^rGQAxq=wwyvvVJV-<LoO7CxflG8"
    "{VQPZ)k6iYE_SGJzir&&+bSEe%6!v&Ng<h#(CZMg>A|6Aih=OHZ^ibuP3DA6+OeUIjgY`>D_ng{af(^TWeRVTgVoUqWAV=8r#x1+lOCIY2A-"
    "j@@{JM-O}+Hjce$;<J#wU>E8SG+6rl3x8y-DYcIECB@?~IIFda3(eknUKc_J_wEM?obMFpA%`=Pl=vq(L&TGAoYpxJJ7tif$A>rMuZbx&k>)"
    "D&g*8Z5uCMNM+8v7RAd#~>Mpyqjx##$$TC<__sX|L(EE3aM3-mYkcyL$aL$!tUWdP2G^HRh6b^%;%3Bq=TQyRK(Ep!qs_-O|`M>)mFkVL5gE"
    "tm&F<>ztl*kG_9I()vR^;StGuO*5R)>y{$HipD+~>>GJ_g80&qgj>OJ!ZFGg@+3YriMGwhuv71|hBf;6XC-sLK8l^RSn-CgZ|m;Ar%%b&+w#"
    "LRl`Xb;Ep?ae{s~#S<HEzTAzx`?pX=d;@?S01@%x3eF^fZKX{t5((@^&Ls<d*b6<?9%KB9LG%~sd*yTLJP8EuL0S^U<bqn(ucIf%ZqE}1*tG"
    ">Aya7mD!S{ErrnML~0T1zW+fs29H6*jaY9(&NO%Bj&NKl$vK8{Zo@<y87MZUR(N^*0E(?`LH#-7k7#HW6eL*3Py@<hx+uI^lEEs60>_)#c65"
    "1jl}$Iq4`dS$66m)wq=|44#&n!Pi_;tZ0m)-i`vhg<_+4-0?iGyTgSv{HGip*eZ6;lY7_fyUEOdep5T+?d>dIb!i&w(veZ0>`esko<>=iDW3"
    "K&3>+x9NcaFh<^%u<02>+z@q@K5ow&O;yP1l2Sl{3Jvjo%*qFUhw?R(Q4fcBE<ht|8w-&wju5HzE@(W$%Ifcvtvv_761b4!*lU3(a8Pw@#cn"
    "tdmi^EGc|J(w)TpXe+YUp2hkaSezqmOW&Q)`&CJxKx6BA?-hG5mZf8tGhdyn|0X=$`1@Fmb46RPS#Xw~Xxt6WzDKNV1WVcycC4Ri<&L|3+0A"
    "Y4jgnS_*P&$e8rD3~UiS6gS!$~P9d&PLoY!u7?rY2q-8Iw<6MZ*VgmV5J#Ee+KkbdTxWvKnH$nGNgvW;361zJ5KyX4`bUT<msD~u1}rmSPCc"
    "Q5F>n|iYS{f_+6_q5RGidK6Hn=Xk5=h;`O2-pd><fg8#>$~;J3azIx=-^~<6o`tY9jz*toE@3EWQ2l<myzY`c>f}%=+H$+f!tv`vHj%oi$Qc"
    "`ToRc&c+`@-o7U+#<TZ|C(w1}LF|Bho6s*^Kw2jq})IhHb#qnF%dPW|eqt`l7!$@g^_sNFWk#kR&!S?#G<}ZOSynD;UI{IYsD{&46Yq4HS%V"
    "TWIA8CH1iWWIpJ;kJY_>Ja&z)OZaD<Jb1i+`(e%NSU9D;(EeH+1bPYi@;qSNt}SuZ5?~;}QO8ywlWAn&U4uW~m+T>6-N!h_&C0r$zY1=Ew0^"
    "YiX#Nn$>!Ky!i)}2YL1kL~*=$O17IMy`$$9M7Skbq^}*@(l6@jkyhY1aI1=CL!xds7%!|<zW<@dr)BSxXbhNF(dPS`e}Zi0WZNbg#QN$o!)i"
    "F!{H(mfk=ppMNxaz5sEo)m<C`3;RS&iedu#?)F2cBYi6}AAXs@YP$>*-d1){bsa9{IIu(Bp=_4T(jpN%Csq9?C4qOuLzmaK!fh3{(|X~(;|G"
    "SxbJ@(}Ahg!jrmj2$w4@0{oL*(b9qGqiNSb>!W)!;*Nl5@sOG3DF~${BqgQ8tCgl>oZo*$S}sj&LVBil7|I(ENRv#)M)Ic?ip!?d(oM9hFl#"
    "R#`3Xal8=$7_iIZZYSy{FKmOM_?tyTrFd{axvrT5<GS)dp7ftY4oeVSQUVGGB*A6ReeuO0b)H(6f>nz!mbumFxmV#~YGWo&LG5J^z#GFvLYo"
    "0Tb>8h~c9K6{hrYLSS{K;{%79ttVPcs@dnp+Fb<TY%<_Ixai>Ys_ume-WKj^ty9ietlQG`h`>Y-P9g-jV(kxbWp@8`+Qq+tf3o*d=2gl4Bd#"
    ")&26p9j$LD-}BBVWb+ioUnl1s>7DNySJ=s)E$e-9**aOl`dw=F48+(XGq=eV9pR-yI@!_d8geX%Y%?@xtZw`9Q(c8k^dxJdjcpzeyTwmP28a"
    "6A@ot64S4Zm3(@maI4=HOUG!?W?+hC3@trAUbpE=b?8+$drn-PDW%fBxS(OsJu+0ZIi$%D>XUPCk7xA>Q2IBUVa6Nu8@TO=wxU;OJZVSQeEo"
    "4k~8y`$138uvJ+ezf>m`M@B073=zO)tFWI<9`(YQO_-r$sBo<G2t%N$i=T~#y<6@ttt=JjU!u&2<SM`B)3=&ep)16{8{k{T_2(=>!-u_r^25"
    "WuM#`!!S(Ef*s+jpOtC&kb^Ayl=NJ==sWzI(*LH7N%*fR(R%4`-tkikMIBtvmdtbZd1+bfQ%M_$kfC4SopD14n3nF_4%1GEMVyo8u$I3lfy*"
    "<S_&6zc@|8AJ$m4|xvl&F&v{T5hsrbuS%s1sYat9{PFhy~a4ibHs`cn!=viq2LYP}4S7=ji0qldEXN^36e;^O&yH!&8$9t6UPf1JC;X$r9^w"
    "1(otmJ$!r;Y7u$m)pP6NS0}C7vWkxhGae6rr`)I&?5!qGIiMCy(Jq399Jwa?y@b|{d0oSF@S=-)^&W@h>oGWJjk>7_+m$W+XnD4_AfmZqZlQ"
    "V0;7^K;nt6`ozioZf4IN~Wa{UjN@2>T+wS+@j)n5ORzE3M^B3o<egN@&;xu%|Cy>)c6;8PusZ}O9nwP*V6+NWxh3K0*eU5sMvTeS)|x5F8YN"
    "nY+x5p6W^yi#~FaZcXHXTle1#)nx*&paePrJBcg{!G}fIf5;fW#*tJTTqUb+inupxF>wP@!8s(d1mDHL;ZhS&)JXmzdE@6wq`l1>IByh6W9d"
    "Do&pP=##AL4H=UL?Prwhjy4?Y#Z%`9CGpvF<yyG4g=4>{S{s!3JFN9gGL^sa&Es%b~u&d!O8k<=Qjro~JU?bnR8~ubnYm18hjx{St=#=j2Gj"
    "DzIShgMP>GSBEY!4|a+dQ>+e>Nk>w8J)eryHJ}eRt-FdWRTWhfC^L9%((@t=&3P_wbFA;YSxgmQ6riju5G;ITK2vK-$F-xyW;5Ri%1F{7IFd"
    "@xUv@+k}Ixrw$z87F^ppGH8X*Pk%LYWOaqnrM3#Xw@VDHF=j11)A)y(QO_RsxTmWFykIQ5oq!DP(GE^ljMD~aIWc}UZ2GDA3)wBLY(ILXJ;`"
    "<jcBl<%4_ebSx&r<tM*Gj<x3Z}|JIdSAH!58C)yW@c1L9<k1-ph^1xb`(l~>~b&idNN$zUHC@zX<t2juFmqS`7kVFIV<-8gn#0M}(?gaI{si"
    "M?#Vra2a7_*5^rQg2WvZh|-M4X&dybXsR6IVizTn<0Z0m=Le>U6bdsDLih<S}B**!}pfAvN@ho56Q0^;i2*{JHqc>x97-e9sg>C{&<nC>E2`"
    "T2KJ)@2Ef&7R&M7B#To5PCFwFI=BEapaE9GwjYYT;2Vj!@Xw>1g9s}S1Ks=k<|5qi614-y&oKSx}r&)U%bq(z3_)!n$ty{>$8OwD*;*hq9bj"
    "|Sd<^B0lRRtGB#v0Zdu=DNk#qr&Fi+Ixx=cSwDVMrX?CC?2(i?+7wv4t(T+M1G$>dLAMvg#D8eLTENNZB_1%ky{TQ?RhB>t)=pY^8-ZN@V`C"
    "tsltym4B=u^LqF%;~&h;WxM7)&A1O`pPPS2ZjV@php}ahWls~yev24#FMQVw-hB)LN+|XwJcDC$UG{TJI+_q`$JoXcoOp=;_VMEY8ePJ=Y)F"
    ">oQMchKC-Hnp6=AM*nCsaLL$Fvg7|U&e<+nh(EpVf=+ZgoS)_0Dscag2m6Jzpl3f7?19<0G@vCAD(bho9S`@`2kDW^5VX)I+(4lU4GUlCwTk"
    "HPEzbE557@8|Jyyc#>$!MdVBr>g7|o6(eRET?T<?-5PMAWzHX8<J9DS_58sO!r=*Mk?i-$qSZvhu4zuPYzeRh%e}_O*mldc|jeJDvZcIV`5?"
    "xMt&5JV&ZrTYRU!KYeFs9Lf=E~bG7C8)2F@~Xjj*n%Q$l_T!52FSj;i}B=NwOcqGdhkPq775{TT^HKg7%LbaZ3zeZU%=~4_qTDJD3Y^0?a+d"
    "?jVm|V;IO|rWdY{;=-pV}l_EGm0DBCE~GusQ6<B0ADe+1-7*&(@K~C)*A1ln2tob-0sta+@>gIHpdFv3KgnSgzZ=FF}}75KOY)#2$_-cCG~v"
    "ZIoqS`X=vJr@oD3(;7UfBf<<@YQk>h;cT!xN_5+)aGE*3MwJ(u<b)Zh!TD(oo<9c*^yrU_s5}$;yh_HXg{1df*Ui}n{H7&e9l*ueKg~8A*Sw"
    "oVJkNV1nIwLuAzPhG^EcxSN$N&SmNtgTDC0Fyk1^1o>N1TgM!{^|Ewtjy<EUk?*wYpBBDbaGL%6-ZUi*4?fW;Y4M{Lvxca6$m3?dA0wTIF5{"
    "srRFE$WLw6<12?<^dH<lZfc?Ug?DA4)M(?-}K-c7Sw=8<eDR@nmH(cfd3zWeW%2lIhIlnZ)injh23Xp^O$sNhNGj3IH#NB3SkAgod^?{s6#q"
    "K?u-@K#z`XVvGA?BwyE(QI#gy?I^n%^ms~gYkwFojjpv9|_Uf17``|9>RJ&amYS(=Wm}W<*A|%WAHD}~C=2(MK%Xw}Fe`s8^N`B5j(C#XAs="
    "6eH^O})yMpSx3>bNFV!-D*pRh4KR966v9nb`GdWqk{<SQc)^9T3YB$-3TX%iFdk+orC~;+G_YzP{Uq%jv;REZ{uTTF3IrEAcFB=(1Yx5v*kL"
    "q`vMMDl+eq6CJ}2<?Am=0&lP)=ZI;=gHK^9+Q|DF3|$jh6d~0U2b$|ve3;JJb?Q%dk$ZGi59ye7xF@3uG*4iZeT>L4rPGts(`pbqb0YjD>C&"
    "9v6fUC)XXVb~QB2(V9v0it{2j(zmfXyq-OzI{fk&e3y$gHq`20e&Pc&g$SBQRj_?o=4jlEA4oyQ=!J(#9h{O`omEZiqMS)(G^s(5}!R?Ee;v"
    "RRr&g{&LOx{f<N?Dv4)b6Tq-+@|)vi6mSJERn*JNRrVnxj_cc!BP8qy`z0RLJb(OkCP$LA-E`cxsUD&?if{50W0hZ<6f{)BnNNuj8qA2Q?D)"
    "HSB<XSgB8jPKP2g$)YCWVnYO5_|AwE5uvzPL<Hz)4J=ZEdI%A4RE_QF-eaT1As<EQ$hEyM&&^<dEyFxAPJXFK(yX5y0PicW{1A4j2>Q=}f>l"
    "J&q5gcP|v3G~xoBecdTzr~7w&Sn&>n`5_WatRhrEfe113j$oBT?A-V~&>ouXOY2IHf<g5AW&PwG-Z<_1@Iy7vTtsa7OceU7xqKo^zp<YO?vy"
    "<;Ed<F?G0{iGHg5>D-lqvGWz;U4yab!P)N&hx31ycZi#va2M!!01h}og<43*19Hy}`Dh}Kozv?yH|h-Xcrc4Uj9XONu5gby!(o>A5H@0}%IT"
    "13;@td#r0t%OanD~drU55$5e9N09KM8SvD_b{W-H)Z*5FVbkKJ{0y_dr(-@yl+lVW^P@^~S-!&1lI_OYrSe0-0dc<SrCZ~iaxRnACQ5(}`nx"
    "nNhuyH$PkG7M~8x?0A5)$4e=@iV!*U03m<0>9e;Q+2}c%>QZLCok6ETO4=NnFh}hg$ovRDBV;2;n|1t%kUTl(X38(*(5_fq&Xkc*ptMBL6v3"
    "dVWasgxvSxqVx#II6yX!|U(StEUPB%YttFjZ`BLNG=VN3YBp>6j7UvPxb^Tn$MgI8wV|n7wX4IvZVzQSz)Fj4Bfe!ZW?AP-GT$2&`TvdKuI="
    "W0O3ZQFu6Q70q$f%5+rS1WHPr={&v5PJBz%4uB&$18YUqLs8VrYspD=<yYuBiiZ7B;UCj&CT#I?HCkS@}3SEMboRo8)srI=dkJlF<R!2>)sR"
    "iQIYm1lg*jSGuEhpV#c~#)cC&cU}AVwASz?*z^@*!ppIszO@`aI{V#xNq>7DzreX6XNR_Q>3H*PdA;~}o|CO}#kHU~JcLbrRu*s$|8Ufspe;"
    "w{`^j>%__r$gznSwXQzEQ&XiVfB(}TU3OK!$)iM8G$CwGIpjX#AKO!bVhd@qx{miVLVeP@2__&Y%`L(Tcku5A&%UE`jB`Fmb_naQqF-O?lL&"
    "tc$h>fKjmqpxU0NpH5LyfuocI`U^n5_4t)>g^TklYP!5%;+llyo~dcc_w3uJ_zj~zKzPh6H;GyQ)_$}#;Ze@?+|S0?zKH=RnIKr>+ufz{0b~"
    "w8-C&l9wSrSE90j?7%4;bKn)Gf9Bsf|C2Ts2uj={x#HFt(vK)Z#T_yO8*@P}eV$#d%-9*Uuh}}5atjan==u-z=#t+x9l{TF=bE-*lGdStg=P"
    "}><a!m2wHA0(O%rVPZd{Uj^n1lH{;Px4)XBB>74xhMBrk_?^=OnJc1~}K<rfV?)Go-Uq^XS?tN?tF@hi|d^DSenajMM9QN}n-{n9iM;Gw|86"
    "5vNGp6}l3;RC*&kaw#o7A1`pS$aT*cE<e)>HaQ72q6gE)nj-VO5mT)jsqgMmrYfjuu7i}#<N1Wqb=`j$@BZsra+eOPvACso9~iubhc-F4;7s"
    "Ek9nmjaBjb+f=R4-tz_vq0$|139PFLlS>UJ($URE6*b8-`AxefZC!;2jtBiD`BI8776?U*`EV`{1)S6$b-B0Ec#a~AaLB-)!#(W7+5d?4*L="
    "x7w$`3e}){mQ@69M6&2*RYk_@Wgd0wE<Y_3|-I(b<Ui+-ksS3T@R>{+Tn<JoYVD4`6{tt6Rn^o9B?MM^XbpWgKgzdd%GD^&tX9gm+;_(y2(3"
    "yl^%%w%@#1O>ijup4kz@_-PyaF4wg^H?Z@Mwm_9v3vyE#YsR7t~9gWZEC2#1vTdaCaZ~sVFUss&FN>*Qo5&jys){$)-*UYE%8e`H)IuDrY;t"
    "we5xl;4Fo*Rk+H)P3Q)9)_z>JX_7rP(==Y>F=|w1ag$D-U0WiL$@l&~smtS0`ECiSDELl*vVnt&t0S<#mm+Zf<if?hWQ&#FsVVb-XZu>x~lX"
    "oY829SK_y5r4N82+}E&O8{fIc>&TW@S^pX}MxFZL5zTcEa%+JqjAD<|lTLBOww}&N?J9e{t`&cU(=o<*BO=O|g;31~9B?A6#o4bJ_0a~%IK`"
    "oiTwn0~d&7uMQ5PmUot$iQDze3@R^ZJOCOua5k~iQwkHKPZ(+6#G#%&oN)wKt!^C`~pr-J+V1z0@N8A=u5EGDk7PJS4H88UL6&n!;ko2w}DA"
    "Z${*s=55+Cb+szg|)yB%?F<a-?!jZTh;Z9yyyz6No;V>B>72!J_<a^mBEx;G=gzTXE?_o`v#w<)PW6H`UyCs3+w4!9fvb&acW~*>$qQcoS<9"
    "KAdguGpO@a-@Z24GlkTON#dr>GWJ>kbLn`xlg)>JvYc%h$${apXk%Oa#oRT_(M;Z~Y4`EUYx)lp-@{oGK{@V&i)#<Mm7;Z^!o52n(VC`Jp_d"
    "@dSVNBe~1ZHsv=RN{EyH4LC!=#h64Po&$;#bb8f^=qX0%D)jQ3xP*$KMQID}vZ(RX1QHnT_D$b2#q>v-jw!l`v|<>KsKI+%l`!;t{U}RmO^9"
    "$_gFt5w(Q*nI7HtE0U1wpgo>@1n+tX(zrv$o5EX7sFoesu93mVpoj@oOUl`)m#_ibyC6@W&}%yB;}eMA3-i(BWbQ5Pz<r^_{pEOy{m}j8Gob"
    "@tbBfblo3hm=osbNx_PMN0PI5G=?-SEFLdVXR#!_ZxdhnMerwz?#J}fyTyu6??$~m1?2Q@bEg*xZZ+Gt|~_Hx1+o78cq^e)x9jqo|5dJ{%Go"
    "#^S(r+7>j9ytrtkh~Y<0>{#qB+Id4&vrP3NgHt1<TkusinimJ`W-z*)Vp9n&Gq_x={~*nhd9-6PAfdFeLSJ4@ixivG*KyP2OZUw#>8XpSs^O"
    "gpQpm<i})6ppczjxGwwe9v*Z-l{9{h~oP?QZfaM(R&Q=|3_w>$4ayy_1Bbp|%cSrG_kl3O_&S6eDL%Ibs))Z!5C)OFIt$}0e)Eb*1S)}7YpY"
    "s!S`XTRx;c1Y|4`VvxKc#cqMLUiO=R(411A3fgbslA({m#iv`}FDx`o1}lwaYxI>)S{BO(L=R_8o9j8*ZyX2hQi0(>WlYojD1QVPEf{{r7SD"
    "wu#NHa(bYlHPxs$@2+}Or#au0?8`On890EFzRrW;{n>u4fn-xeD(U1n1{_wXdqziRtK#*RAj}>WxchmN>KtRYVzdXuh6UA1>eD2Yd;}`mfE_"
    "a0-)2QUm^yp=b;eICR=AHJM-X`<{O0_3@)^8!4SAm+%PhI}lB&3y$UL3;-NfgYoM?Ec_IvqN>^hxua0EOFADg;ougspx&0y?O?dL@NUz&e1-"
    ">d$@!}eqUS!H}XeE<AYxpR+kh0i-*rNYW#{p@AmibV_c)<2a$6OAR;i3rY~cX4ekTnNwP56V_A!|{z{I&n0@+pfjr^=72giMLKTPZlqQL(<8"
    "Lx7PkoenOv(OfTx5i}X&?={GY!_rYW?;F_)fpUgg=Ux{-%b$wVnuREwZ%ZOmM{!RMs?eJ9n&+}_Az4dU1vp{V!?A?;yDNfJtaccd}{F&S`d0"
    "8`l8SegXPF>&PuW0II+H}slM$L03q}u91;_*Y_+45@sL9#;`pN{Dq?(>p{<I>YH*_`u<Yp^fMpEJ6#0S4(csx>o8QHU`^_B(JF?eIWw=c)w`"
    ">|p6R-mp*Y+R(mj%SCuvGPn%(uG97Y7Hr4fQR091A-{hdo?hO{-y6m-VZTNl<G(P-!khT3i#iO1dFl^quWzDSoyGsBeSAY>&jg=B-X}k~3;i"
    "-o#T3rZUE6iN`md!{tNJuCuYnG&^ZZS+_d>E*fXB^y`NYX}qWgpn$m81mUr1`tb7Hlm7PuzAc?qkUR3{fF8Zn~NW%Tau@SY@lgPu|o#DAL#r"
    "U~xbuR0VHShiK<Qoy~o!{w^NiLee$BIRW|hUvVRbLM4f^AHr_zx-&1PjWJ;EB`3M7d7T8=cDW4!^ER{FuP@4y@S8CD8hH}mnDJj*g5Iqd$jH"
    "=G2z|^^~{H1ev9z`0Wob3Vg"
)
FONT={
"A":("01110","10001","10001","11111","10001","10001","10001"),
"C":("01111","10000","10000","10000","10000","10000","01111"),
"D":("11110","10001","10001","10001","10001","10001","11110"),
"E":("11111","10000","10000","11111","10000","10000","11111"),
"F":("11111","10000","10000","11110","10000","10000","10000"),
"H":("10001","10001","10001","11111","10001","10001","10001"),
"I":("01110","00100","00100","00100","00100","00100","01110"),
"L":("10000","10000","10000","10000","10000","10000","11111"),
"M":("10001","11011","10101","10101","10001","10001","10001"),
"N":("10001","11001","10101","10011","10001","10001","10001"),
"O":("01110","10001","10001","10001","10001","10001","01110"),
"P":("11110","10001","10001","11110","10000","10000","10000"),
"R":("11110","10001","10001","11110","10100","10010","10001"),
"S":("01111","10000","10000","01110","00001","00001","11110"),
"T":("11111","00100","00100","00100","00100","00100","00100"),
"U":("10001","10001","10001","10001","10001","10001","01110"),
" ":("00000",)*7,
}

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","map","spin","polar","base","installed"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    r=a.project_root.resolve(strict=True)
    if not (r/"DOT_TASK.md").is_file() or not (r/"assets").is_dir():raise ValueError("actual user project checkout required")
    a.asset=r/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=r/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("keep output local under Studio")
    return a

def unpack_land():
    b=zlib.decompress(base64.b85decode(LAND.encode("ascii")));off=2
    num=struct.unpack_from("<H",b)[0];island=[]
    for i in range(num):
        rings=struct.unpack_from("<H",b,off)[0];off+=2;pol=[]
        for j in range(rings):
            n=struct.unpack_from("<H",b,off)[0];off+=2;points=[];x=y=0
            for dx,dy in struct.iter_unpack("<hh",b[off:off+n*4]):
                x+=dx;y+=dy;points.append((x/12.,y/12.))
            off+=n*4;pol.append(points)
        island.append(pol)
    if off!=len(b) or len(island)!=127:raise ValueError("geographic shoreline payload")
    return island

def land_mask(w,h):
    filled=np.zeros((h,w),dtype=np.bool_)
    for pol in unpack_land():
        ys={}
        for ring in pol:
            tr=[((lon+180.)*w/360.,(90.-lat)*h/180.) for lon,lat in ring]
            for a,b in zip(tr,tr[1:]+tr[:1]):
                x,y=a;xx,yy=b
                if y==yy:continue
                if y>yy:x,xx=xx,x;y,yy=yy,y
                ya=max(0,math.ceil(y-.5));yb=min(h,math.ceil(yy-.5))
                inv=(xx-x)/(yy-y)
                for j in range(ya,yb):ys.setdefault(j,[]).append(x+(j+.5-y)*inv)
        for y,x in ys.items():
            x.sort()
            for a,b in zip(x[::2],x[1::2]):
                aa=max(0,math.ceil(a-.5));bb=min(w,math.ceil(b-.5))
                if aa<bb:filled[y,aa:bb]=True
    return filled

def atlas_rgb(w=4096,h=2048):
    land=land_mask(w,h)
    x=(np.arange(w,dtype=np.float32)[None,:]+.5)*360./w-180.
    y=90.-(np.arange(h,dtype=np.float32)[:,None]+.5)*180./h
    rng=np.random.default_rng(470222);g=rng.random((h,w),dtype=np.float32)-.5
    tint=.019*np.sin(x*.081+np.sin(y*.178))+.019*np.cos(y*.12+x*.033)+.017*g
    warm=.029*np.cos((y-18.)*.020)*(1.+.48*np.cos(x*.021+y*.03))
    arr=np.empty((h,w,3),dtype=np.float32)
    land_rgb=(.758,.661,.485);sea_rgb=(.566,.649,.656)
    for i in range(3):arr[...,i]=np.where(land,land_rgb[i]+tint+warm,sea_rgb[i]+.33*tint-.46*warm)
    coast=(land!=np.roll(land,1,axis=1))|(land!=np.roll(land,1,axis=0))
    g1=np.maximum(np.clip((.125-abs((x+7.5)%15.-7.5))/.108,0.,1.),
                  np.clip((.139-abs((y+7.5)%15.-7.5))/.116,0.,1.))
    eq=np.clip((.156-abs(y))/.152,0.,1.)
    prime=np.clip((.109-abs(x))/.114,0.,1.)
    score=.092*g1+.094*coast+.118*eq+.050*prime
    arr-=score[...,None]
    def label(s,lon,lat,scale=3,ink=(.304,.361,.355)):
        xx=int((lon+180.)/360.*w);yy=int((90.-lat)/180.*h)
        a=xx-(len(s)*7-2)*scale//2;b=yy-7*scale//2
        for j,l in enumerate(s):
            for row,txt in enumerate(FONT[l]):
                for col,v in enumerate(txt):
                    if v=="1":
                        x=a+(7*j+col)*scale;y=b+row*scale
                        if 0<=x<x+scale<=w and 0<=y<y+scale<=h:
                            arr[y:y+scale,x:x+scale]=.27*arr[y:y+scale,x:x+scale]+.73*np.array(ink,dtype=np.float32)
    for s,x,y in (("NORTH AMERICA",-105.,51.),("SOUTH AMERICA",-60.,-16.),("AFRICA",21.,5.),
                  ("ASIA",93.,47.),("EUROPE",16.,50.),("AUSTRALIA",135.,-26.),
                  ("PACIFIC",-139.,11.),("ATLANTIC",-38.,15.),("INDIAN",78.,-25.),
                  ("SOUTHERN",-46.,-59.)):
        label(s,x,y,max(1,w//1365))
    return np.clip(arr,0.,1.)

def xyz(r,lat,lon):
    k=lon+PHASE
    a=r*math.cos(lat)*math.cos(k);b=r*math.cos(lat)*math.sin(k);z=r*math.sin(lat)
    return (a*UX[0]+z*AX[0],b,ZC+a*UX[2]+z*AX[2])

def sphere(c,m):
    nlat,nlong=83,180
    q=math.acos(4.69/R);v=[];f=[];uv=[];num=nlat*nlong
    for r in (R,RI):
        for j in range(nlat):
            t=-q+2*q*j/(nlat-1)
            for i in range(nlong):
                k=-math.pi+math.tau*i/nlong
                v.append(xyz(r,t,k))
    def z(i):return .5+(-q+2*q*i/(nlat-1))/math.pi
    for ix in (0,num):
        for j in range(nlat-1):
            for i in range(nlong):
                k=(i+1)%nlong;a=ix+j*nlong
                f.append((a+i,a+k,a+nlong+k,a+nlong+i))
                lo,hi=i/nlong,(i+1)/nlong
                uv.append(((lo,z(j)),(hi,z(j)),(hi,z(j+1)),(lo,z(j+1))))
    for j in (0,nlat-1):
        for i in range(nlong):
            k=(i+1)%nlong;a=j*nlong
            f.append((a+i,a+k,a+num+k,a+num+i))
            uv.append(((i/nlong,z(j)),((i+1)/nlong,z(j)),((i+1)/nlong,z(j)+.00062),(i/nlong,z(j)+.00062)))
    o=solid(EARTH,v,f,uv,m,c,(0.,0.))
    for p in o.data.polygons:p.use_smooth=p.index<2*(nlat-1)*nlong
    return o

def piece(c,n,vfu,m,pose=lambda x,y,z:(x,y,z)):
    v,f,u=vfu
    return solid(n,[pose(*p) for p in v],f,u,m,c,(0.,0.))

def pol(x,y,t):
    return (UX[0]*x+AX[0]*t,y,ZC+UX[2]*x+AX[2]*t)

def axis_mech(c,m):
    wood,pale,bronze,black,leather,silver=m
    for sg,n in ((-1.,"S"),(1.,"N")):
        def ends(a,b):return sorted((sg*a,sg*b))
        a,b=ends(175.25,192.32)
        piece(c,n+"_stationary_polar_sleeve_with_axle_bore",annulus(0.,0.,6.81,4.25,a,b,64),bronze,pol)
        a,b=ends(173.27,203.42)
        piece(c,n+"_independent_polar_pin",blank(circle(0.,0.,4.03,72),flat(a),flat(b)),silver,pol)
        a,b=ends(175.55,178.32)
        piece(c,n+"_dark_polar_thrust_washer",annulus(0.,0.,8.83,4.16,a,b,64),black,pol)
        a,b=ends(200.44,205.57)
        piece(c,n+"_burnished_axis_end_cap",blank(circle(0.,0.,8.87,80),flat(a),flat(b)),bronze,pol)

def meridian(t,r,y=0.):
    return (AX[0]*r*math.cos(t)+UX[0]*r*math.sin(t),y,
            ZC+AX[2]*r*math.cos(t)+UX[2]*r*math.sin(t))

def merid_arc(c,m):
    wood,pale,bronze,black,leather,silver=m
    pr=((187.5,-3.58),(189.0,-5.58),(199.08,-5.58),(201.4,-4.01),
        (201.4,4.01),(199.08,5.58),(189.0,5.58),(187.5,3.58))
    steps=155;N=len(pr);v=[];f=[];uv=[]
    for i in range(steps):
        t=math.radians(1.55+176.9*i/(steps-1))
        for r,y in pr:v.append(meridian(t,r,y))
    for j in range(steps-1):
        a=j*N
        for i in range(N):
            k=(i+1)%N;f.append((a+i,a+k,a+k+N,a+i+N))
            uv.append(((i/N,j/(steps-1)),((i+1)/N,j/(steps-1)),((i+1)/N,(j+1)/(steps-1)),(i/N,(j+1)/(steps-1))))
    for j in (0,steps-1):
        f.append(tuple(j*N+i for i in range(N)))
        uv.append(tuple(((i%2)*.8,i/N) for i in range(N)))
    q=solid(BAND,v,f,uv,bronze,c,(0.,0.))
    for p in q.data.polygons:p.use_smooth=p.index<len(f)-2
    for style in ("main","minor"):
        vs=[];fs=[];uv=[]
        for j in range(5,180,5):
            if (j%15==0)!=(style=="main"):continue
            a=math.radians(j);w=math.radians(.149 if style=="main" else .083)
            r=194.91 if style=="main" else 196.24
            outline=[(r,a-w),(198.42,a-w),(198.42,a+w),(r,a+w)]
            v,f,u=blank(outline,flat(5.49),flat(5.76))
            k=len(vs);vs.extend(meridian(t,d,y) for d,t,y in v);fs.extend(tuple(i+k for i in p) for p in f);uv.extend(u)
        solid(style.title()+"_recessed_ink_meridian_graduations",vs,fs,uv,black,c,(0.,0.))
    q=rounded(-28.83,28.83,-14.85,14.85,8.6)
    piece(c,"Stout_bolted_meridian_floor_pedestal_saddle",blank(q,flat(638.66),flat(655.94)),bronze)

def pedestal(c,m):
    wood,pale,bronze,black,leather,silver=m
    def lathe(n,seq,matl):
        K=120
        v=[(r*math.cos(math.tau*i/K),r*math.sin(math.tau*i/K),z) for r,z in seq for i in range(K)]
        f=[tuple(range(K-1,-1,-1))]
        for j in range(len(seq)-1):
            a=j*K
            for i in range(K):
                q=(i+1)%K;f.append((a+i,a+q,a+q+K,a+i+K))
        f.append(tuple(range(len(v)-K,len(v))))
        uv=[[(.5+v[i][0]/117.+v[i][2]/458.,.5+v[i][1]/116.) for i in p] for p in f]
        o=solid(n,v,f,uv,matl,c,(0.,0.))
        for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    lathe("Long_oiled_hardwood_pedestal",
          ((41.64,136.),(46.67,143.),(47.43,162.),(45.13,188.50),(37.49,217.),
           (30.53,248.),(27.57,291.7),(25.16,359.),(24.26,435.),
           (24.41,490.),(27.81,544.),(32.28,600.36),(29.85,625.42),(28.38,638.19)),wood)
    lathe("Bronze_foot_hub_turned_collar",((46.55,179.4),(47.61,181.18),(46.09,188.72),(44.21,196.11)),bronze)
    lathe("Matte_bronze_neck_ferrule",((30.2,618.75),(30.57,622.25),(30.27,633.64),(29.39,641.25)),bronze)
    for i in range(3):
        a=math.radians(8.+i*120.);co,si=math.cos(a),math.sin(a)
        n=f"Leg_{i+1}"
        def pose(x,y,z):return x*co-y*si,x*si+y*co,z
        # Radial wood leg sweeps upward with a tapered rectangular oval section.
        rows=((212.83,17.3,16.5,9.1),(205.15,20.1,22.3,13.74),(187.47,23.1,31.44,15.81),
              (161.9,24.8,49.93,16.9),(138.3,24.2,70.5,18.42),(112.33,22.89,96.07,19.8),
              (87.14,20.62,125.8,20.34),(63.13,18.35,151.64,20.18),(46.74,18.11,162.92,19.94),
              (39.25,16.61,164.28,16.88))
        shape=[[(x,y,z) for y,z in rounded(-w,w,z-h,z+h,.69*h)] for x,w,z,h in rows]
        k=len(shape[0]);v=[p for row in shape for p in row];f=[tuple(range(k-1,-1,-1))]
        for j in range(len(shape)-1):
            b=j*k
            for t in range(k):
                q=(t+1)%k;f.append((b+t,b+q,b+q+k,b+t+k))
        f.append(tuple(range(len(v)-k,len(v))))
        uv=[[(v[j][0]/235.+.03,v[j][1]/58.+.5) for j in p] for p in f]
        o=piece(c,n+"_swept_outer_solid_wood_stretcher",(v,f,uv),wood,pose)
        for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
        p=rounded(185.83,210.7,-17.19,17.19,7.2)
        piece(c,n+"_separate_nominal_floor_contact_puck",blank(p,flat(0.),flat(10.62)),leather,pose)
        q=annulus(0.,158.18,6.03,2.93,47.4,49.55,56)
        piece(c,n+"_brushed_outer_strut_fastener",q,bronze,lambda y,z,x:pose(x,y,z))

def materials(out):
    timber=material_beech(out);timber.name="H047 warm oiled ash • floor pedestal"
    for im in bpy.data.images:
        if im.name.startswith("H002 Beech "):im.name=im.name.replace("H002 Beech ",FAMILY)
    paper,b=mat("H047 satin antique map over ivory composite",.585,(.429,.498,.475))
    with tempfile.TemporaryDirectory(prefix="h047_atlas_",dir=out) as tmp:
        f=Path(tmp)/"native_earth_land_atlas_4096.png";png(f,atlas_rgb())
        im=bpy.data.images.load(str(f),check_existing=False);im.name=MAP;im.colorspace_settings.name="sRGB";im.pack()
        nt=paper.node_tree;t=nt.nodes.new("ShaderNodeTexImage");t.image=im;t.extension="REPEAT"
        nt.links.new(t.outputs["Color"],b.inputs["Base Color"])
    return (timber,paper,mat("H047 warm tobacco • satin bronze cage and foot collars",.451,(.284,.190,.126),.64)[0],
            mat("H047 ink • meridian etchings and thrust rings",.654,(.076,.066,.051),.14)[0],
            mat("H047 dark felt • independent floor pads",.837,(.044,.036,.031))[0],
            mat("H047 mellow nickel • polar pins",.374,(.343,.321,.274),.68)[0])

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H047 Meridian Vale • standalone tilted floor globe",sc.collection)
    c["references"]=list(REFS)
    c["atlas_attribution"]="Made with Natural Earth. Free vector and raster map data at naturalearthdata.com. Public domain; coastline illustration only."
    m=materials(a.out);s=collection("01 • Spinnable open-axis ivory map shell and polar sleeves",c)
    sphere(s,m[1]);axis_mech(s,m)
    merid_arc(collection("02 • Original graduated half meridian and saddle",c),m)
    pedestal(collection("03 • Swept ash tripod and independent floor contacts",c),m)
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,lim=200.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=lim/1000.)
    return tuple(1000.*v for v in o.matrix_world@q) if ok else None

def rad3(p):return math.sqrt(p[0]**2+p[1]**2+(p[2]-ZC)**2)

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    stats=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            amin=min((f.calc_area() for f in bm.faces),default=0.)
            if bad or not o.data.uv_layers or vol<=0. or amin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min_face={amin}, UV={len(o.data.uv_layers)}")
            e=len(bm.verts)-len(bm.edges)+len(bm.faces)
            if n==EARTH and e!=0:raise ValueError("polar bores or hollow globe topology missing")
            stats.append((n,raw,bad,round(vol,12),e))
        finally:bm.free()
    g=obs[EARTH]
    a=pol(0.,0.,R+30)
    if cast(g,a,tuple(-s for s in AX),2*R+55.) is not None:raise ValueError("true globe polar hole missing")
    for s,n in ((1.,"N"),(-1.,"S")):
        b=obs[n+"_stationary_polar_sleeve_with_axle_bore"]
        p=pol(0.,0.,s*210.)
        d=tuple(-s*a for a in AX)
        if cast(b,p,d,60.) is not None or cast(b,pol(5.4,0.,s*210.),d,60.) is None:
            raise ValueError("actual polar sleeve bore missing")
        if cast(obs[BAND],p,d,43.) is not None:
            raise ValueError("meridian metal obstructs the pivot bore")
    q=cast(g,(280.,0.,ZC),(-1,0,0))
    if q is None:raise ValueError("missing globe shell near equator")
    close(rad3(q),R,.09,"real earth shell radial measurement")
    rb=min(rad3(tuple(1000.*w for w in obs[BAND].matrix_world@x.co)) for x in obs[BAND].data.vertices)
    if rb-R<11.6:raise ValueError("meridian shaft interferes with globe rotation")
    for n,o in obs.items():
        if n.endswith("_floor_contact_puck"):
            z=1000.*min((o.matrix_world@v.co).z for v in o.data.vertices)
            close(z,0.,.03,"all three tripod feet meet floor plane")
    return {"format":label,"passed":True,"parts":stats,"globe_diameter_mm":2.*R,
            "polar_tilt_degrees":AZ,"axis_rotation_clearance_mm":round(rb-R,3),
            "atlas_source":"Natural Earth 1:110m Land 5.1.2, public domain, non-political coast outline"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        ims=[i for i in bpy.data.images if i.name.startswith(FAMILY)]
        m=bpy.data.images.get(MAP)
        if len(ims)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in ims) or not m or not m.packed_file or tuple(m.size)!=(4096,2048):
            raise ValueError("native hardwood PBR and cartographic 4K image not packed")
        d["packed_atlas_and_three_hardwood_maps"]=len(ims)+1
    else:
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            q=json.loads(f.read(k))
        im=q.get("images",[])
        if len(q.get("meshes",[]))!=EXPECTED or len(im)<4 or any("bufferView" not in i for i in im):
            raise ValueError("GLB independent meshes and embedded wood+map images required")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UVs required")
        d["glb_embedded_images"]=len(im)
    print("H047 QA "+json.dumps(d),flush=True)

def stage(sc,installed):
    c=collection("Photo only • desaturated blue slate reading nook",sc.collection)
    blue,_=mat("Photo only • smoke olive slate plaster",.874,(.102,.138,.136))
    floor,_=mat("Photo only • soft dusty mineral floor",.84,(.184,.177,.152))
    coat_rect(c,"Photo stone floor",-2420.,2420.,-1130.,2060.,-54.,-.44,floor,r=16.4,ed=0.)
    coat_rect(c,"Photo dark plaster backdrop",-1550.,1550.,-569.,-534.3,-2.,2180.,blue,r=11.8,ed=0.)
    if installed:
        wood,_=mat("Photo only • matte dark tan walnut base molding",.773,(.174,.119,.084))
        coat_rect(c,"Photo shallow reading alcove architrave",498.,562.,-535.,-483.,-1.,1882.,wood,r=8.1,ed=0.)
        coat_rect(c,"Photo horizontal low plaster base trim",-1510.,1501.,-536.,-499.,-.46,70.,wood,r=6.0,ed=0.)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;stage(sc,a.view=="installed")
    if a.view=="spin":
        q=Vector((0.,0.,ZC/1000.))
        m=Matrix.Translation(q)@Matrix.Rotation(math.radians(129.),4,Vector(AX))@Matrix.Translation(-q)
        o=sc.objects[EARTH];o.matrix_world=m@o.matrix_world
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(1.12 if a.view in ("hero","installed") else .82))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.28
    sc.world=bpy.data.worlds.new("Photo only • dark leafy room setting");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.532,.574,.601,1.)
    bg.inputs["Strength"].default_value=.39
    for tag,p,w,width,height,col,aimat in (
        ("Long warm pedestal key",(-.662,1.014,1.459),85.,.597,.931,(1.,.895,.745),(0.,0.,.650)),
        ("Cool cartography fill",(.616,.927,1.298),44.,.555,.735,(.865,.938,1.),(0.,0.,.846)),
        ("Matte cap soft kick",(.231,-.212,1.211),32.,.473,.391,(1.,.942,.85),(0.,0.,.802)),
        ("Warm foot readability",(-.427,.481,.391),15.,.335,.29,(1.,.908,.783),(0.,0.,.191))):
        bpy.ops.object.light_add(type="AREA",location=p);l=bpy.context.object
        l.name="Photo only • "+tag;l.data.energy=w;l.data.shape="RECTANGLE";l.data.size=width;l.data.size_y=height
        l.data.color=col;aim(l,aimat)
    if a.view=="hero":pos,look,zoom=(.444,1.975,1.057),(0.,0.,.540),1.066
    elif a.view=="map":pos,look,zoom=(.173,.921,.985),(0.,0.,.849),.478
    elif a.view=="spin":pos,look,zoom=(.114,.895,.929),(0.,0.,.85),.481
    elif a.view=="polar":
        p=pol(0.,0.,195.);l=tuple(f/1000. for f in p)
        pos=(l[0]+.135,.453,l[2]+.117);look=(l[0]-.028,0.,l[2]-.046);zoom=.28
    elif a.view=="base":pos,look,zoom=(.432,.83,.376),(0.,0.,.119),.571
    else:pos,look,zoom=(.549,2.343,1.294),(.109,0.,.556),1.233
    bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0011;aim(cam,look)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli();{"build":build,"audit":audit,"render":render}[a.action](a)

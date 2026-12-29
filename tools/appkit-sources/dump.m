#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#include <dlfcn.h>
/* kind  class  super  +/-  selector  image : every method of AppKit/UIFoundation code and every class of those images */
static const char *img(const char *p) { if (!p) return NULL; const char *s = strrchr(p, '/'); s = s ? s + 1 : p;
    return (!strcmp(s, "AppKit") || !strcmp(s, "UIFoundation")) ? s : NULL; }
int main(void) {
    dlopen("/System/Library/Frameworks/AppKit.framework/AppKit", RTLD_NOW);
    unsigned n; Class *all = objc_copyClassList(&n);
    for (unsigned i = 0; i < n; i++) {
        Class c = all[i]; const char *ci = img(class_getImageName(c));
        const char *sup = class_getSuperclass(c) ? class_getName(class_getSuperclass(c)) : "-";
        if (ci) printf("C\t%s\t%s\t\t\t%s\n", class_getName(c), sup, ci);
        else printf("S\t%s\t%s\t\t\t\n", class_getName(c), sup);
        for (int meta = 0; meta < 2; meta++) {
            unsigned m; Method *ml = class_copyMethodList(meta ? object_getClass(c) : c, &m);
            for (unsigned j = 0; j < m; j++) {
                Dl_info d; const char *mi = NULL;
                if (dladdr((void *)method_getImplementation(ml[j]), &d)) mi = img(d.dli_fname);
                if (mi) printf("M\t%s\t%s\t%c\t%s\t%s\n", class_getName(c), sup, meta ? '+' : '-', sel_getName(method_getName(ml[j])), mi);
            }
            free(ml);
        }
    }
    return 0;
}

// Blood UI 0.0.25 has no file URL event. This adapter forwards a single
// explicit Finder/Dock or window drop to the same Blood file loader.
#ifdef __APPLE__
#import <Cocoa/Cocoa.h>
static NSString *pending;
static BOOL acceptURL(NSURL *url) {
    if (pending || !url.isFileURL || (url.host.length && ![url.host isEqual:@"localhost"]) ||
        ![url.path.pathExtension.lowercaseString isEqual:@"conf"] || !url.path.isAbsolutePath) return NO;
    pending = [url.path copy];
    return YES;
}
@interface CascadeDocuments : NSView
@end
@implementation CascadeDocuments
- (void)open:(NSAppleEventDescriptor *)event reply:(NSAppleEventDescriptor *)reply {
    NSAppleEventDescriptor *list = [event paramDescriptorForKeyword:keyDirectObject];
    if (list.numberOfItems == 1) acceptURL([list descriptorAtIndex:1].fileURLValue);
}
- (NSView *)hitTest:(NSPoint)point {return nil;}
- (NSDragOperation)draggingEntered:(id<NSDraggingInfo>)sender {
    return pending ? NSDragOperationNone : NSDragOperationCopy;
}
- (BOOL)performDragOperation:(id<NSDraggingInfo>)sender {
    NSArray *urls = [sender.draggingPasteboard readObjectsForClasses:@[NSURL.class]
        options:@{NSPasteboardURLReadingFileURLsOnlyKey:@YES}];
    return urls.count==1 && acceptURL(urls.firstObject);
}
@end
static CascadeDocuments *receiver;
uint64_t cascade_document(int32_t action, unsigned char *buf, size_t cap) {
    if (action==1) {
        receiver=[[CascadeDocuments alloc] initWithFrame:NSZeroRect];
        [[NSAppleEventManager sharedAppleEventManager] setEventHandler:receiver
          andSelector:@selector(open:reply:) forEventClass:kCoreEventClass andEventID:kAEOpenDocuments];
    } else if (action==2 && !receiver.superview) {
        NSView *root=NSApp.keyWindow.contentView ?: NSApp.windows.firstObject.contentView;
        if (root) {
            receiver.frame=root.bounds;
            receiver.autoresizingMask=NSViewWidthSizable|NSViewHeightSizable;
            [receiver registerForDraggedTypes:@[NSPasteboardTypeFileURL]];
            [root addSubview:receiver];
        }
    } else if (action==0 && pending) {
        NSData *bytes=[pending dataUsingEncoding:NSUTF8StringEncoding];
#if !__has_feature(objc_arc)
        [pending release];
#endif
        pending=nil;
        if (bytes.length<=cap) { [bytes getBytes:buf length:bytes.length]; return bytes.length; }
    }
    return 0;
}
#else
#include <stdint.h>
#include <stddef.h>
uint64_t cascade_document(int32_t action, unsigned char *buf, size_t cap) {return 0;}
#endif

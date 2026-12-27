/* The CSP blocks style="" attributes in generated HTML. Templates use data-style="" instead,
 * and this applies them through the CSSOM (allowed by the CSP) before the browser paints. */
(function(){'use strict';
 const apply=el=>{el.style.cssText+=';'+el.dataset.style;el.removeAttribute('data-style')};
 const scan=root=>{if(root.nodeType!==1)return;if(root.hasAttribute('data-style'))apply(root);root.querySelectorAll('[data-style]').forEach(apply)};
 scan(document.documentElement);
 new MutationObserver(list=>list.forEach(m=>m.addedNodes.forEach(scan))).observe(document.documentElement,{childList:true,subtree:true});
})();

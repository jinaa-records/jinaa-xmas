import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import {dedup,prune,weld,resample,quantize,meshopt,reorder} from '@gltf-transform/functions';import {MeshoptEncoder,MeshoptDecoder} from 'meshoptimizer';
await MeshoptEncoder.ready;await MeshoptDecoder.ready;const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder,'meshopt.decoder':MeshoptDecoder});
const d=await io.read(process.argv[2]);
for(const m of d.getRoot().listMeshes())for(const p of m.listPrimitives())console.log(m.getName(),p.listSemantics().join(),p.getAttribute('POSITION').getCount());
await d.transform(dedup(),prune({keepAttributes:true}),resample(),meshopt({encoder:MeshoptEncoder,level:'high',quantizePosition:13,quantizeNormal:10,quantizeTexcoord:12,quantizeWeight:8,quantizeColor:8}));
await io.write(process.argv[3],d);for(const a of d.getRoot().listAnimations())console.log(a.getName(),a.listChannels().length);console.log(d.getRoot().listExtensionsUsed().map(e=>e.extensionName))

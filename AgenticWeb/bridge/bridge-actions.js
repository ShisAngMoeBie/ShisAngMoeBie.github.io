import { App } from "../script.js";
export function registerActions(actions){
 actions.register({name:"get_aigent_state",description:"Read aiGent public testnet deployments: 11 chains, AIG tokens, explorers. Public page data only.",effect:"read",availability:"bridge",callerOrigins:["*"],inputSchema:{type:"object",properties:{},additionalProperties:false},execute:()=>App.page.getState()});
 actions.register({name:"check_chain_live",description:"Live read-only RPC check: block number and AIG total supply for one aiGent testnet chain.",effect:"read",availability:"bridge",callerOrigins:["*"],inputSchema:{type:"object",additionalProperties:false,required:["chain"],properties:{chain:{type:"string"}}},execute:(a)=>App.page.checkChain(a.chain)});
}

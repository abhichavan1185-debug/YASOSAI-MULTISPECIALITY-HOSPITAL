import AIWorkspace from '../components/AIWorkspace.jsx';
import { PageHeader } from '../components/ui.jsx';

export default function AIAssistant() {
  return (
    <>
      <PageHeader
        title="YASOSAI Universal AI Agent"
        subtitle="Voice & text · Hospital operations · Medical knowledge · Multilingual (EN / HI / MR / TE)"
      />
      <AIWorkspace />
    </>
  );
}

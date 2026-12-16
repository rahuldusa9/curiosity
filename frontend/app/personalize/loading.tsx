import { LoadingScreen } from "@/components/ui/LoadingScreen";

export default function PersonalizeLoading() {
  return (
    <LoadingScreen
      label="Personalize"
      title="Loading your profile..."
      subtitle="Fetching your interests and reading settings."
    />
  );
}

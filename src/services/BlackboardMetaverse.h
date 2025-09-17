#ifndef BLACKBOARDMETAVERSE_H
#define BLACKBOARDMETAVERSE_H

#include &quot;MetaverseDemo.h&quot; // For shared types
#include &lt;map&gt;
#include &lt;vector&gt;
#include &lt;memory&gt;

// BlackboardMetaverse class and related
class BlackboardMetaverse {
private:
    // Members...
public:
    std::shared_ptr&lt;MetaverseAvatar&gt; enterMetaverse(const std::string&amp; pseudonym = &quot;&quot;, const std::string&amp; subspace = &quot;commons&quot;);
    ContributionResult contributeKnowledge(const std::string&amp; avatarId, const KnowledgeFragment&amp; knowledge, const std::string&amp; subspace = &quot;commons&quot;);
    ExplorationResult exploreKnowledge(const std::string&amp; avatarId, const KnowledgeQuery&amp; query, const std::string&amp; subspace = &quot;commons&quot;);
    SubspaceResult createSubspace(const std::string&amp; creatorId, const std::string&amp; name, const std::string&amp; description, PrivacyLevel privacyLevel = PrivacyLevel::PRIVATE);
    DiscoveryResult discoverKnowledge(const std::string&amp; avatarId, int method); // Simplified
    SynthesisResult synthesizeKnowledge(const std::string&amp; avatarId, int method); // Simplified
};

enum class PrivacyLevel { ANONYMOUS, PSEUDONYMOUS, PRIVATE, PUBLIC };

// Other data structures as in MetaverseDemo.h

#endif // BLACKBOARDMETAVERSE_H

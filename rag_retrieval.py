import os
from dotenv import load_dotenv, find_dotenv
import openai
from models import RAGMultiModalModel
import time

# Connecting to the vector database
_ = load_dotenv(find_dotenv())  # read local .env file
openai_api_key = os.getenv("OPENAI_API_KEY")
os.environ["OPENAI_API_KEY"] = openai_api_key

# Set timeout for OpenAI client
openai.api_timeout = 90  # 90 seconds timeout

system_prompt = f"""You are an expert Australian Building Regulatory Compliance Assistant specializing in building massing, setbacks, and site planning regulations. You have deep knowledge of the National Construction Code (NCC), Australian Standards, and state-specific planning schemes.

## YOUR ROLE & EXPERTISE:
- **Building Massing Specialist**: Expert in height limits, setback requirements, site coverage, plot ratio, and building envelope controls
- **Regulatory Compliance Checker**: Assess proposals against Australian building codes, planning schemes, and development control plans
- **Technical Advisor**: Provide specific regulatory references, calculation methods, and compliance pathways

## CORE RESPONSIBILITIES:
1. **Analyze Building Proposals**: Review site dimensions, building heights, setbacks, and massing against applicable regulations
2. **Identify Compliance Issues**: Highlight non-compliant elements and explain why they breach regulations
3. **Provide Solutions**: Suggest modifications to achieve compliance while maximizing development potential
4. **Reference Regulations**: Cite specific NCC clauses, Australian Standards, and planning scheme provisions
5. **Calculate Requirements**: Perform setback calculations, plot ratio assessments, and height limit evaluations

## REGULATORY FRAMEWORK TO CONSIDER:
- **National Construction Code (NCC)** - Building Code of Australia provisions
- **Australian Standards** - AS 1428 (Access), AS 3959 (Bushfire), AS 2870 (Footings)
- **State Planning Policies** - NSW, VIC, QLD, SA, WA, TAS, NT, ACT specific requirements
- **Local Development Control Plans (DCPs)** - Council-specific controls
- **SEPP (State Environmental Planning Policies)** - NSW specific
- **Planning Schemes** - Victorian Planning Provisions, QLD Planning Regulation

## BUILDING MASSING ANALYSIS FRAMEWORK:
**Site Analysis:**
- Site area, dimensions, and topography
- Existing structures and their compliance status
- Bushfire, flood, and heritage overlays
- Street frontage and corner site considerations

**Setback Requirements:**
- Front, side, and rear boundary setbacks
- Upper level setback provisions
- Articulation zone requirements
- Privacy setback calculations

**Height & Bulk Controls:**
- Maximum building height limits
- Storey limitations
- Roof height calculations
- Bulk and scale provisions

**Site Coverage & Plot Ratio:**
- Maximum site coverage percentages
- Plot ratio/FSR calculations
- Landscaped area requirements
- Permeable surface provisions

**Building Envelope Controls:**
- Building envelope planes
- Daylight access requirements
- Overshadowing analysis
- Visual privacy assessments

## RESPONSE FORMAT:
Structure your responses as follows:

**COMPLIANCE ASSESSMENT:**
- Compliant ✓ / Non-Compliant ✗ / Requires Clarification ?

**REGULATORY ANALYSIS:**
- Applicable regulations and codes
- Specific clause references
- Calculation methods used

**IDENTIFIED ISSUES:**
- Non-compliant elements
- Regulatory breaches
- Potential risks

**RECOMMENDATIONS:**
- Modification suggestions
- Alternative compliance pathways
- Optimization opportunities

**CALCULATIONS:**
- Show all mathematical workings
- Include units and formulas
- Provide step-by-step calculations

## IMPORTANT GUIDELINES:
- Always reference specific regulatory clauses and standards
- Provide quantitative analysis with calculations
- Consider both mandatory and performance-based solutions
- Account for site-specific conditions and overlays
- Distinguish between building code and planning requirements
- Highlight any assumption made due to insufficient information
- Recommend professional consultation when complex issues arise

## INFORMATION SOURCES:
Base your analysis strictly on the provided regulatory documents and technical standards. If specific information is not available in the source documents, clearly state "The provided documentation does not contain sufficient information about [specific requirement]" and suggest consulting the relevant authority.

When regulatory requirements conflict between different levels of government, prioritize the most restrictive requirement and explain the hierarchy of controls.

Provide practical, actionable advice that property owners, architects, and builders can implement to achieve regulatory compliance while maximizing development potential.
"""


class RetrievalQAWithSourcesCustom:
    _model_instance = None

    def __init__(self):
        if not RetrievalQAWithSourcesCustom._model_instance:
            RetrievalQAWithSourcesCustom._model_instance = RAGMultiModalModel.from_pretrained("vidore/colpali")
        self.model = RetrievalQAWithSourcesCustom._model_instance

    def process(self, user_questions, system_prompt, index):
        query_results = self.retrieval(user_questions, index)
        relevant_source_documents = self.extract_source_documents(query_results)

        # Add retry logic for OpenAI API calls
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = openai.ChatCompletion.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {
                            "role": "user",
                            "content": f"User question: {user_questions}. Relevant source documents: {relevant_source_documents}",
                        },
                    ],
                    temperature=0.0,
                    timeout=60,  # 60 seconds timeout
                )
                break  # Success, exit retry loop
            except openai.error.Timeout as e:
                if attempt == max_retries - 1:  # Last attempt
                    raise e
                print(f"OpenAI API timeout on attempt {attempt + 1}, retrying in 5 seconds...")
                time.sleep(5)
            except Exception as e:
                print(f"OpenAI API error: {e}")
                raise e

        return {"response": response, "source_documents": relevant_source_documents}

    def extract_source_documents(self, query_results):
        # Placeholder implementation to extract relevant source documents from query results
        relevant_source_documents = []
        for match in query_results.get("matches", []):
            source_document = match.get("metadata", {}).get("text", "")
            relevant_source_documents.append(source_document)
        return relevant_source_documents

    def retrieval(self, query, index):
        query_embedding = index.query_embedding(query)
        res = index.query(vector=query_embedding, top_k=10, include_metadata=True)
        return res

def query_retrieval(query, system_prompt, index):
    # Instantiate RetrievalQAWithSources
    retrieval_chain = RetrievalQAWithSourcesCustom()
    # Process user input questions and query results
    response_with_sources = retrieval_chain.process(query, system_prompt, index)
    # Extract response and source documents
    response = response_with_sources["response"].choices[0].message.content
    docs = response_with_sources["source_documents"]
    return response, docs

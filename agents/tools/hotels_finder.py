import os
from typing import Optional

import serpapi
from langchain.pydantic_v1 import BaseModel, Field
from langchain_core.tools import tool

# from pydantic import BaseModel, Field


class HotelsInput(BaseModel):
    q: str = Field(description='Location of the hotel')
    check_in_date: str = Field(description='Check-in date. The format is YYYY-MM-DD. e.g. 2025-11-22')
    check_out_date: str = Field(description='Check-out date. The format is YYYY-MM-DD. e.g. 2025-11-28')
    sort_by: Optional[str] = Field(default='8', description='Parameter is used for sorting the results. Default is sort by highest rating')
    adults: Optional[int] = Field(default=1, description='Number of adults. Default to 1.')
    children: Optional[int] = Field(default=0, description='Number of children. Default to 0.')
    rooms: Optional[int] = Field(default=1, description='Number of rooms. Default to 1.')
    hotel_class: Optional[str] = Field(
        default=None, description='Parameter defines to include only certain hotel class in the results. for example- 2,3,4')


class HotelsInputSchema(BaseModel):
    params: HotelsInput


@tool(args_schema=HotelsInputSchema)
def hotels_finder(params: HotelsInput):
    '''
    Find hotels using the Google Hotels engine.

    Returns:
        dict: Hotel search results.
    '''

    search_params = {
        'api_key': os.environ.get('SERPAPI_API_KEY'),
        'engine': 'google_hotels',
        'hl': 'en',
        'gl': 'us',
        'q': params.q,
        'check_in_date': params.check_in_date,
        'check_out_date': params.check_out_date,
        'currency': 'USD',
        'adults': params.adults,
        'children': params.children,
        'rooms': params.rooms,
        'sort_by': params.sort_by,
    }
    
    # Only add hotel_class if it's provided
    if params.hotel_class:
        search_params['hotel_class'] = params.hotel_class

    try:
        search = serpapi.search(search_params)
        results = search.data
        properties = results.get('properties', [])[:5]

        enhanced = []
        for p in properties:
            item = p.copy()
            # Try to attach a direct Google Hotels link if present
            # Some responses include a 'link' field; otherwise build a generic search link
            if 'link' in p and isinstance(p['link'], str):
                item['booking_link'] = p['link']
            else:
                # Fallback: generic Google Hotels search for the query
                item['booking_link'] = f"https://www.google.com/travel/hotels?q={params.q}"

            # Attach an image/logo if available (photos or thumbnail)
            image_url = None
            if isinstance(p.get('photos'), list) and p['photos']:
                first_photo = p['photos'][0]
                if isinstance(first_photo, dict) and 'thumbnail' in first_photo:
                    image_url = first_photo.get('thumbnail')
                elif isinstance(first_photo, str):
                    image_url = first_photo
            if not image_url and isinstance(p.get('thumbnail'), str):
                image_url = p['thumbnail']
            if image_url:
                item['image_url'] = image_url
                # Provide a small, inline-friendly thumbnail snippet to avoid huge images in output
                item['image_md'] = (
                    f'<img src="{image_url}" width="64" height="64" '
                    f'style="object-fit:cover;border-radius:4px;vertical-align:middle;margin-right:6px">'
                )

            enhanced.append(item)

        return enhanced
    except Exception as e:
        return f"Error searching hotels: {str(e)}"
